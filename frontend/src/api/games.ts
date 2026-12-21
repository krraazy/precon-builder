// Saved game logs (app.py's /api/games routes, kept by pcb/accounts.py): what happened at the playtest table, line
// by line, for whoever played it. The app keeps the log only: no cards in hand, no piles.
import type { Idea } from "./audit"
import type { LogNote } from "@/screens/playtest/types"

import { api } from "./client"

export type LogSeat = { id: string; player: string; deck: string; commander: string; life: number | null }
export type LogLine = { turn: number; seat: string; text: string; ev?: LogNote[] }
/** What the app counted from one seat's game (pcb/gamefacts.py). Facts in plain words; nothing is graded. */
export type SeatFacts = {
  id: string
  deck: string
  mulligans: number
  /** The turns the commander came from the command zone. */
  commander: number[]
  /** What the counters across games add up; a key is missing when the game never got far enough to show it. */
  flags: Record<string, boolean>
  facts: { label: string; value: string }[]
  /** Where in the log each thing the counts watch showed up. */
  moments: { turn: number; key: string; text: string }[]
  /** How the game was played, apart from what it says about the deck. The table knows no rules: each may be right. */
  checks: { turn: number; text: string }[]
  /** What this game showed, with how often the same came up in the deck's last games and the audit's lines. */
  review?: DeckFacts["counters"]
  audit?: DeckFacts["audit"]
  saved?: DeckFacts["saved"]
  turns: { turn: number; lands: string[]; plays: string[] }[]
}
/** `counted` is false for a game saved before the table wrote notes that can be counted. */
export type GameFacts = { counted: boolean; seats: SeatFacts[] }
/** One line of an audit in short: what the deck has, what the audit aims for, and how the audit put it. */
/** Request swaps: ideas for each audit line beside one counter. A line in its range (`off` false) has none. */
export type Swaps = { deck: string; counter: string; audit: { id: string; name: string; bracket: number }; lines: (AuditLine & { off: boolean; ideas: Idea[] })[] }
export type AuditLine = { key: string; label: string; value: string; aim: string; said: string }
/** One deck across its last ten counted games: how often each thing came up. */
export type DeckFacts = {
  deck: string
  games: number
  /** `check`: the lines of the audit the player ran on this deck that speak to this counter (none without one). */
  counters: { key: string; label: string; n: number; of: number; check: AuditLine[] }[]
  /** The audit the lines come from, and the deck in My Decks with this name (where a counter can be pinned). */
  audit: { id: string; name: string; bracket: number } | null
  saved: { id: string; name: string } | null
  commander: { turns: number[]; of: number } | null
  last: { id: string; started: number; flags: string[] }[]
}
/** One game in the list. `started` and `saved` are seconds. */
export type GameSummary = { id: string; started: number; saved: number; turns: number; lines: number; title: string }
export type SavedGame = GameSummary & { seats: LogSeat[]; log: LogLine[]; rules: { life: number | null; mulligan: string }; facts?: GameFacts }
/** What the table sends: the game's log as it is now. `started` is milliseconds, as the table counts. */
export type GameToSave = { id: string; started?: number; turn: number; rules?: { life: number; mulligan: string }; seats: LogSeat[]; log: LogLine[] }

export const gamesApi = {
  list: () => api<{ games: GameSummary[] }>("/api/games"),
  decks: () => api<{ decks: DeckFacts[] }>("/api/games/decks"),
  /** Pin to builder: one counter becomes a note on that deck in My Decks. */
  swaps: (deck: string, key: string) => api<Swaps>("/api/games/swaps", { deck, key }),
  pin: (deck: string, key: string) => api<{ pinned: { id: string; name: string } }>("/api/games/pin", { deck, key }),
  open: (id: string) => api<{ game: SavedGame }>("/api/games/open", { id }),
  remove: (id: string) => api<{ games: GameSummary[] }>("/api/games/delete", { id }),
}
