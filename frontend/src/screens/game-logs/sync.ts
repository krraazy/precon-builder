// Saves the playtest table's game log. "The game log can never fail" (the user's rule): every change is written on
// this device first (localStorage), then sent to the app, which keeps it for the player's account (or their guest id).
// What couldn't be sent waits here and goes out again on the next change, when the browser is back online and when
// the app is opened again. A game is saved from its second turn on, so a hand that was only looked at isn't a game.
import { create } from "zustand"

import type { GameToSave } from "@/api/games"
import { useTable } from "@/screens/playtest/store"
import { logId, type Game } from "@/screens/playtest/types"

const KEY = "one-shot-game-logs"
const WAIT = 2000 // ms after the last move before the log is sent
const MOST = 50 // games kept waiting on this device

type Waiting = Record<string, { game: GameToSave; mark: string }>

/** What the Game Logs screen says about saving: how many games still wait on this device, and when one was saved. */
export const useLogSync = create<{ waiting: number; saved: number }>(() => ({ waiting: 0, saved: 0 }))

const read = (): Waiting => {
  try {
    return (JSON.parse(localStorage.getItem(KEY) ?? "{}") as Waiting) || {}
  } catch {
    return {}
  }
}
const write = (waiting: Waiting) => {
  try {
    localStorage.setItem(KEY, JSON.stringify(waiting))
  } catch {
    // No room or no storage: the game is still on the table and is sent from there.
  }
  useLogSync.setState({ waiting: Object.keys(waiting).length })
}

/** The log alone: who sat where with which deck, and every line. No hands, no piles. */
export function toSave(game: Game): GameToSave | null {
  const id = logId(game)
  if (!id || game.turn < 2 || !game.log.length) return null
  return {
    id,
    started: game.started,
    turn: game.turn,
    rules: game.rules,
    seats: game.seats.map((s) => ({ id: s.id, player: s.player, deck: s.deck ?? "", commander: s.commander, life: s.life })),
    log: game.log.map((e) => ({ turn: e.turn, seat: e.seat, text: e.text, ...(e.ev ? { ev: e.ev } : {}) })),
  }
}

const markOf = (game: GameToSave) => `${game.turn}:${game.log.length}:${game.log.at(-1)?.text ?? ""}:${game.seats.map((s) => s.life).join(",")}`

let timer: number | undefined
let sending = false

/** Sends every waiting game. One that the app refuses as damaged is dropped; one that couldn't be sent stays. */
async function flush(leaving = false) {
  if (sending) return
  sending = true
  try {
    for (const [id, entry] of Object.entries(read())) {
      let res: Response
      try {
        res = await fetch("/api/games/save", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ game: entry.game }), keepalive: leaving })
      } catch {
        break // offline: try again later
      }
      // Only the app itself answers JSON: a proxy's error page for an app that isn't running means "later".
      const answered = (res.headers.get("Content-Type") ?? "").includes("application/json")
      if (!answered || res.status >= 500 || res.status === 429) break
      const waiting = read()
      // A newer copy written while this one was on its way stays for the next round.
      if (waiting[id]?.mark === entry.mark) {
        delete waiting[id]
        write(waiting)
      }
      if (res.ok) useLogSync.setState({ saved: Date.now() })
    }
  } finally {
    sending = false
  }
}

function keep(game: Game) {
  const log = toSave(game)
  if (!log) return
  const waiting = read()
  const mark = markOf(log)
  if (waiting[log.id]?.mark === mark) return
  waiting[log.id] = { game: log, mark }
  const ids = Object.keys(waiting)
  for (const old of ids.slice(0, Math.max(0, ids.length - MOST))) delete waiting[old]
  write(waiting)
  window.clearTimeout(timer)
  timer = window.setTimeout(() => void flush(), WAIT)
}

/** Starts saving: called once when the app opens. Answers with the way to stop. */
export function startLogSync() {
  useLogSync.setState({ waiting: Object.keys(read()).length })
  let last = ""
  const stop = useTable.subscribe((table) => {
    const log = toSave(table.game)
    const mark = log ? `${log.id}:${markOf(log)}` : ""
    if (mark === last) return
    last = mark
    keep(table.game)
  })
  const now = () => void flush()
  const leaving = () => {
    if (document.visibilityState === "hidden") void flush(true)
  }
  window.addEventListener("online", now)
  document.addEventListener("visibilitychange", leaving)
  void flush()
  return () => {
    stop()
    window.clearTimeout(timer)
    window.removeEventListener("online", now)
    document.removeEventListener("visibilitychange", leaving)
  }
}
