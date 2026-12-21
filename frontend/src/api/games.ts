// Saved game logs (app.py's /api/games routes, kept by pcb/accounts.py): what happened at the playtest table, line
// by line, for whoever played it. The app keeps the log only: no cards in hand, no piles.
import { api } from "./client"

export type LogSeat = { id: string; player: string; deck: string; commander: string; life: number | null }
export type LogLine = { turn: number; seat: string; text: string }
/** One game in the list. `started` and `saved` are seconds. */
export type GameSummary = { id: string; started: number; saved: number; turns: number; lines: number; title: string }
export type SavedGame = GameSummary & { seats: LogSeat[]; log: LogLine[]; rules: { life: number | null; mulligan: string } }
/** What the table sends: the game's log as it is now. `started` is milliseconds, as the table counts. */
export type GameToSave = { id: string; started?: number; turn: number; rules?: { life: number; mulligan: string }; seats: LogSeat[]; log: LogLine[] }

export const gamesApi = {
  list: () => api<{ games: GameSummary[] }>("/api/games"),
  open: (id: string) => api<{ game: SavedGame }>("/api/games/open", { id }),
  remove: (id: string) => api<{ games: GameSummary[] }>("/api/games/delete", { id }),
}
