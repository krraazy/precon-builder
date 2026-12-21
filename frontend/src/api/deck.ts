// A deck built by hand, as app.py's /api/deck routes send it (pcb/decks.py). The app looks cards up and counts;
// the player picks every card and writes every tag.
import type { LandOdds } from "@/mocks/audit-detail"

import { api } from "./client"

export type RawCard = {
  name: string
  mana_cost: string
  mv: number
  type_line: string
  type: string
  ci: string
  image: string | null
  /** Who painted the art on that image (Scryfall), for the credit beside an art crop. */
  artist?: string | null
  oracle_text: string
  price: number | null
  pt: string | null
  scryfall_uri: string | null
  can_lead: boolean
}
export type RawDeckCard = RawCard & { qty: number; tags: string[]; flags: string[] }
export type DeckPayload = {
  id: string
  name: string
  updated: number
  commanders: RawCard[]
  colors: string
  cards: RawDeckCard[]
  /** Cards kept beside the deck. They are never counted, checked or audited. */
  considering: RawDeckCard[]
  /** The art the player picked, by card name. */
  printings: Record<string, Printing>
  can_undo: boolean
  can_redo: boolean
  tags: string[]
  stats: {
    cards: number
    price: number
    priced: boolean
    avg_mv: number | null
    curve: { mv: number; count: number }[]
    /** The same curve, split by card type. */
    curve_kinds: ({ mv: number } & Record<CurveKind, number>)[]
    lands: number
    nonlands: number
    median_mv: number | null
    total_mv: number
    /** Draw odds from the land count (pcb/odds.py); null until the deck is big enough to draw from. */
    odds: LandOdds | null
    types: { type: string; count: number }[]
    colors: { color: string; pips: number; sources: number }[]
  }
  notes: { key: string; text: string }[]
  unread: { line: string; suggestions: string[] }[]
  decklist: string
  /** Notes the player pinned from Game Logs > By deck (pcb/decks.py `pin`). Older payloads have none. */
  pins?: { id: string; text: string; source: string; at: number }[]
}
export type CurveKind = "Creature" | "Instant" | "Sorcery" | "Artifact" | "Enchantment" | "Other"
export type Printing = { set: string; number: string }
/** One printing of a card, for the art picker. */
export type FoundPrinting = Printing & { set_name: string; released: string; image: string; artist: string | null }
export type Board = "deck" | "maybe"
/** One deck in My Decks (decks.summary). `art` is the commander's art alone, for the deck's tile; `artist` painted it. */
export type DeckSummary = { id: string; name: string; updated: number; created: number; commanders: string[]; image: string | null; art: string | null; artist?: string | null; colors: string; cards: number }
export type NewDeck = { name?: string; commander?: string; text?: string }
/** What a card search answers with (app.card_summary). */
export type FoundCard = { name: string; mana_cost: string; type_line: string; cmc: number; price: number | null }

export const deckApi = {
  list: () => api<{ decks: DeckSummary[] }>("/api/decks"),
  create: (form: NewDeck) => api<DeckPayload>("/api/deck/new", form),
  open: (id: string) => api<DeckPayload>("/api/deck/open", { id }),
  add: (id: string, name: string, qty = 1, board: Board = "deck") => api<DeckPayload>("/api/deck/add", { id, name, qty, board }),
  move: (id: string, name: string, to: Board) => api<DeckPayload>("/api/deck/move", { id, name, to }),
  undo: (id: string, redo = false) => api<DeckPayload>("/api/deck/undo", { id, redo }),
  printings: (id: string, name: string) => api<{ name: string; printings: FoundPrinting[] }>("/api/deck/printings", { id, name }),
  /** No printing puts the usual art back. */
  printing: (id: string, name: string, printing?: Printing) => api<DeckPayload>("/api/deck/printing", { id, name, ...printing }),
  qty: (id: string, name: string, qty: number) => api<DeckPayload>("/api/deck/qty", { id, name, qty }),
  unpin: (id: string, pin: string) => api<DeckPayload>("/api/deck/unpin", { id, pin }),
  tags: (id: string, name: string, tags: string[]) => api<DeckPayload>("/api/deck/tags", { id, name, tags }),
  rename: (id: string, name: string) => api<DeckPayload>("/api/deck/rename", { id, name }),
  commander: (id: string, names: string[]) => api<DeckPayload>("/api/deck/commander", { id, names }),
  importList: (id: string, text: string) => api<DeckPayload>("/api/deck/import", { id, text }),
  line: (id: string, line: string, name?: string) => api<DeckPayload>("/api/deck/line", { id, line, name }),
  remove: (id: string) => api<{ decks: DeckSummary[] }>("/api/deck/delete", { id }),
  cards: (q: string) => api<{ results: FoundCard[] }>(`/api/cardsearch?q=${encodeURIComponent(q)}`),
  commanders: (q: string) => api<{ results: FoundCard[] }>(`/api/search?q=${encodeURIComponent(q)}`),
}
