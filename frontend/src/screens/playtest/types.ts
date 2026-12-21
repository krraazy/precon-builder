// The playtest table: a free-play sandbox. The player moves every card; nothing here knows the rules.

export type ZoneName = "library" | "hand" | "battlefield" | "graveyard" | "exile" | "command"

export type TableCard = {
  /** One id per physical card on the table, so two Islands are two cards. */
  id: string
  name: string
  typeLine: string
  image: string | null
  /** Who painted the art on that image (for a deck's cover credit when the deck is dealt again). */
  artist?: string
  tapped?: boolean
  faceDown?: boolean
  token?: boolean
  commander?: boolean
  counters?: { label: string; n: number }[]
  /** Mana value, for the pile panel's filter. */
  mv?: number
  /** Printed power and toughness, as "2/4". Kept in every pile. */
  pt?: string
  /** The player's own power and toughness on the battlefield, in place of the printed ones. */
  power?: number
  toughness?: number
  /** Damage marked on it this turn. */
  damage?: number
  /** Where the card lies on its owner's battlefield, in card widths from the top left corner under the top bar, so
   *  the layout keeps its shape when the cards scale with the window. The player puts it anywhere. */
  x?: number
  y?: number
}

export const MANA = ["W", "U", "B", "R", "G", "C"] as const
export type Mana = (typeof MANA)[number]

export type Seat = {
  id: string
  player: string
  /** The deck's own name, as it was picked (older saved games have none: show the commander). */
  deck?: string
  commander: string
  life: number
  poison: number
  energy: number
  experience: number
  storm: number
  /** Floating mana: emptied when the phase or the turn changes. */
  mana: Record<Mana, number>
  /** How many times the commander was cast from the command zone ({2} more each time). */
  casts: number
  /** Commander damage taken, by the seat that dealt it. */
  commanderDamage: Record<string, number>
  /** The opening hand is still to be kept: the table shows it large with Mulligan and Keep. */
  opening?: boolean
  /** Mulligans taken on the opening hand. The first is free; each one after puts a card on the bottom. */
  mulligans?: number
  /** The top card of the library lies face up. */
  topRevealed?: boolean
  zones: Record<ZoneName, TableCard[]>
}

export const PHASES = ["Untap", "Upkeep", "Draw", "Main 1", "Combat", "Main 2", "End"] as const
export type Phase = (typeof PHASES)[number]

/** What a log line means, for counting (pcb/gamefacts.py reads these from the saved log; nobody reads the words).
 *  The table knows no rules: a "play" is a card put on the battlefield, a "cast" an instant or sorcery that left the
 *  hand for the graveyard or exile. */
export type LogNote =
  | { k: "turn" }
  | { k: "play"; card?: string; land?: boolean; from: ZoneName; mv?: number; cmd?: boolean }
  | { k: "cast"; card: string; mv?: number }
  | { k: "mulligan"; opening?: boolean }
  | { k: "keep"; n: number; bottom: number }
  | { k: "draw"; n: number }

export type LogEvent = { id: string; turn: number; seat: string; text: string; ev?: LogNote[] }

/** The rules picked when a game is set up. */
export type Rules = {
  life: number
  /** Commander: the first mulligan is free, then one card to the bottom for each one after. London: one card to the
   *  bottom for every mulligan. */
  mulligan: "commander" | "london"
}

export type Game = {
  /** The game's own name for its saved log (Game Logs). Games dealt before logs were saved have none: their start
   *  time stands in (`logId`). */
  id?: string
  /** When the game was dealt (ms). Every game the player starts has one; the sample table has none. */
  started?: number
  rules?: Rules
  turn: number
  /** The seat whose turn it is. */
  active: string
  /** The seat the player is sitting in right now (the large one). */
  viewing: string
  phase: Phase
  seats: Seat[]
  log: LogEvent[]
}

export const isLand = (c: TableCard) => /\bLand\b/.test(c.typeLine.split("//")[0])

/** A creature's numbers as the table shows them: the printed (or set) power and toughness, moved by its +1/+1 and
 *  -1/-1 counters, and what is left of the toughness after damage. None for a card with no numbers at all. */
export function stats(c: TableCard) {
  // A card with no printed numbers (a land, say) reads 0/0 once the player gives it some.
  const [p = 0, t = 0] = (c.pt ?? "").split("/").map((n) => parseInt(n, 10) || 0)
  if (c.pt === undefined && c.power === undefined && c.toughness === undefined) return null
  const bump = (c.counters?.find((k) => k.label === "+1/+1")?.n ?? 0) - (c.counters?.find((k) => k.label === "-1/-1")?.n ?? 0)
  const power = (c.power ?? p) + bump
  const toughness = (c.toughness ?? t) + bump
  const damage = c.damage ?? 0
  return { power, toughness, damage, left: toughness - damage, changed: c.power !== undefined || c.toughness !== undefined }
}

/** A new game's id: when it started plus a few random letters. */
export const newGameId = () => `g${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`
/** The id a game's log is saved under, or none for the sample table (it was never started). */
export const logId = (game: Game) => game.id ?? (game.started ? `g${game.started}` : null)
