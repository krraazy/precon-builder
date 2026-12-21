// The playtest table: a free-play sandbox. The player moves every card; nothing here knows the rules.

export type ZoneName = "library" | "hand" | "battlefield" | "graveyard" | "exile" | "command"

export type TableCard = {
  /** One id per physical card on the table, so two Islands are two cards. */
  id: string
  name: string
  typeLine: string
  image: string | null
  tapped?: boolean
  faceDown?: boolean
  token?: boolean
  commander?: boolean
  counters?: { label: string; n: number }[]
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
  /** The top card of the library lies face up. */
  topRevealed?: boolean
  zones: Record<ZoneName, TableCard[]>
}

export const PHASES = ["Untap", "Upkeep", "Draw", "Main 1", "Combat", "Main 2", "End"] as const
export type Phase = (typeof PHASES)[number]

export type LogEvent = { id: string; turn: number; seat: string; text: string }

export type Game = {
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
