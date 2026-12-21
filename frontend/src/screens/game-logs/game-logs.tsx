import { MessagesSquare, Swords, Trash2 } from "lucide-react"
import { useCallback, useEffect, useState } from "react"

import { gamesApi, type GameSummary, type SavedGame } from "@/api/games"
import { Alert, AlertAction, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { cn } from "@/lib/utils"
import { sampleGames } from "@/mocks/games"
import { useAccount } from "@/screens/account/account-context"

import { ClaudeDialog } from "./claude-dialog"
import { Review } from "./facts"
import { useLogSync } from "./sync"

const when = (seconds: number) => new Date(seconds * 1000).toLocaleString(undefined, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" })
const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`

/** One saved game, read turn by turn: the same words the playtest table wrote. */
function Log({ game }: { game: SavedGame }) {
  const many = game.seats.length > 1
  const who = (id: string) => {
    const seat = game.seats.find((s) => s.id === id)
    return seat?.deck || seat?.commander || "A deck"
  }
  const turns = [...new Set(game.log.map((e) => e.turn))]
  // The turns where something the counts watch showed up, marked in the log itself.
  const moments = (game.facts?.seats ?? []).flatMap((seat) => seat.moments.map((m) => ({ ...m, seat: seat.id })))
  return (
    <div className="space-y-5">
      {turns.map((t) => (
        <section key={t}>
          <h3 className="mb-1.5 text-xs font-medium text-muted-foreground">Turn {t}</h3>
          <ol className="space-y-1.5 text-sm">
            {game.log
              .filter((e) => e.turn === t)
              .map((e, i) => (
                <li key={i}>
                  {many && <span className="text-muted-foreground">{who(e.seat)}: </span>}
                  {e.text}
                </li>
              ))}
          </ol>
          {moments
            .filter((m) => m.turn === t)
            .map((m, i) => (
              <p key={i} className="mt-1.5 rounded-md border bg-elevated px-2.5 py-1.5 text-sm">
                {many && <span className="text-muted-foreground">{who(m.seat)}: </span>}
                {m.text}
              </p>
            ))}
        </section>
      ))}
    </div>
  )
}

/** Every game the player played at the playtest table, newest first, and one of them open. The table saves them by
 *  itself. Until the app answers (the hosted preview), the sample game shows and nothing on it can be changed. */
export function GameLogs() {
  const { me, show } = useAccount()
  const sync = useLogSync()
  const [games, setGames] = useState<GameSummary[] | null>(null)
  const [loaded, setLoaded] = useState(false)
  const [game, setGame] = useState<SavedGame | null>(null)
  const [error, setError] = useState("")
  const [doomed, setDoomed] = useState(false)
  const [asking, setAsking] = useState(false)
  const live = games !== null

  const open = useCallback((id: string) => {
    gamesApi
      .open(id)
      .then((r) => {
        setGame(r.game)
        setError("")
      })
      .catch((e: unknown) => setError(e instanceof Error ? e.message : "Something went wrong."))
  }, [])

  // Read the list when the screen opens and again each time the table saves a game.
  useEffect(() => {
    gamesApi
      .list()
      .then((r) => {
        setGames(r.games)
        setGame((now) => (now && r.games.some((g) => g.id === now.id) ? now : null))
        if (r.games[0]) open(r.games[0].id)
      })
      .catch(() => {
        // The app can't be reached: the sample game shows instead.
        setGames(null)
        setGame(sampleGames[0])
      })
      .finally(() => setLoaded(true))
  }, [open, sync.saved])

  const list: GameSummary[] = games ?? sampleGames
  if (!loaded) return <div className="flex-1" />
  return (
    <div className="flex flex-1 flex-col gap-4">
      {!live && (
        <Alert>
          <AlertTitle>This is a sample game</AlertTitle>
          <AlertDescription>The One Shot app isn't answering, so your own games can't be shown. Start it with python3 app.py.</AlertDescription>
        </Alert>
      )}
      {live && sync.waiting > 0 && (
        <Alert>
          <AlertTitle>{plural(sync.waiting, "game")} waiting to be saved</AlertTitle>
          <AlertDescription>The log is kept on this device and is sent as soon as the app can be reached. Nothing is lost.</AlertDescription>
        </Alert>
      )}
      {live && me?.public && !me.account && me.mail && list.length > 0 && (
        <Alert>
          <AlertTitle>These games are saved in this browser's name</AlertTitle>
          <AlertDescription>Sign in to keep them with your account and read them on any device.</AlertDescription>
          <AlertAction>
            <Button variant="outline" onClick={() => show(true)}>
              Sign in
            </Button>
          </AlertAction>
        </Alert>
      )}
      {error && (
        <Alert className="border-transparent bg-fail-surface">
          <AlertTitle className="text-fail">That didn't work</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}
      {list.length === 0 ? (
        <div className="flex flex-1 flex-col items-center justify-center gap-2 rounded-xl border border-dashed p-10 text-center">
          <p className="text-2xl font-semibold tracking-tight">No games yet</p>
          <p className="max-w-md text-sm text-muted-foreground">Play a game at the playtest table and its log is kept here by itself, from the second turn on. You don't have to save anything.</p>
          <Button className="mt-4" onClick={() => (window.location.hash = "playtest")}>
            <Swords />
            Open the playtest table
          </Button>
        </div>
      ) : (
        <div className="grid flex-1 items-start gap-4 lg:grid-cols-[20rem_1fr]">
          <ul className="flex flex-col gap-1">
            {list.map((g) => (
              <li key={g.id}>
                <Button
                  variant="ghost"
                  className={cn("h-auto min-h-14 w-full flex-col items-start gap-0.5 px-3 py-2 text-left whitespace-normal", game?.id === g.id && "bg-elevated")}
                  disabled={!live}
                  onClick={() => open(g.id)}
                >
                  <span className="line-clamp-2 text-sm font-medium">{g.title || "A game"}</span>
                  <span className="text-xs font-normal text-muted-foreground tabular-nums">
                    {when(g.started)} · {plural(g.turns, "turn")} · {plural(g.lines, "move")}
                  </span>
                </Button>
              </li>
            ))}
          </ul>
          {game && (
            <section className="rounded-xl border bg-card">
              <header className="flex flex-wrap items-center gap-2 border-b p-4">
                <div className="min-w-0 flex-1">
                  <h2 className="truncate text-base font-semibold tracking-tight">{game.title || "A game"}</h2>
                  <p className="text-xs text-muted-foreground tabular-nums">
                    {when(game.started)} · {plural(game.turns, "turn")} · {plural(game.lines, "move")}
                    {game.seats.some((s) => s.life !== null) && ` · life ${game.seats.map((s) => s.life ?? "?").join(" / ")}`}
                  </p>
                </div>
                <Button variant="outline" onClick={() => setAsking(true)}>
                  <MessagesSquare />
                  Talk this game through with Claude
                </Button>
                <Button variant="ghost" size="icon" aria-label="Delete this game" disabled={!live} onClick={() => setDoomed(true)}>
                  <Trash2 />
                </Button>
              </header>
              <div className="grid items-start gap-6 p-4 xl:grid-cols-2">
                <div>
                  <h3 className="mb-3 text-sm font-medium">The game, turn by turn</h3>
                  <Log game={game} />
                </div>
                <Review key={game.id} game={game} live={live} onError={setError} />
              </div>
            </section>
          )}
        </div>
      )}
      {asking && game && <ClaudeDialog game={game.id} live={live} onClose={() => setAsking(false)} />}
      {doomed && game && (
        <Dialog open onOpenChange={(o) => !o && setDoomed(false)}>
          <DialogContent className="sm:max-w-md">
            <DialogHeader>
              <DialogTitle>Delete this game?</DialogTitle>
              <DialogDescription>Its log is gone for good. Your other games stay as they are.</DialogDescription>
            </DialogHeader>
            <DialogFooter>
              <Button variant="outline" onClick={() => setDoomed(false)}>
                Keep it
              </Button>
              <Button
                variant="outline"
                className="text-fail"
                onClick={() => {
                  setDoomed(false)
                  gamesApi
                    .remove(game.id)
                    .then((r) => {
                      setGames(r.games)
                      setGame(null)
                      if (r.games[0]) open(r.games[0].id)
                    })
                    .catch((e: unknown) => setError(e instanceof Error ? e.message : "Something went wrong."))
                }}
              >
                Delete the game
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      )}
    </div>
  )
}
