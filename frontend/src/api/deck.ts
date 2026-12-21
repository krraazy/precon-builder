// A deck built by hand, as app.py's /api/deck routes send it (pcb/decks.py). The app looks cards up and counts;
// the player picks every card and writes every tag.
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
  tags: string[]
  stats: {
    cards: number
    price: number
    priced: boolean
    avg_mv: number | null
    curve: { mv: number; count: number }[]
    types: { type: string; count: number }[]
    colors: { color: string; pips: number; sources: number }[]
  }
  notes: { key: string; text: string }[]
  unread: { line: string; suggestions: string[] }[]
  decklist: string
}
/** One deck in My Decks (decks.summary). `art` is the commander's art alone, for the deck's tile; `artist` painted it. */
export type DeckSummary = { id: string; name: string; updated: number; created: number; commanders: string[]; image: string | null; art: string | null; artist?: string | null; colors: string; cards: number }
export type NewDeck = { name?: string; commander?: string; text?: string }
/** What a card search answers with (app.card_summary). */
export type FoundCard = { name: string; mana_cost: string; type_line: string; cmc: number; price: number | null }

export const deckApi = {
  list: () => api<{ decks: DeckSummary[] }>("/api/decks"),
  create: (form: NewDeck) => api<DeckPayload>("/api/deck/new", form),
  open: (id: string) => api<DeckPayload>("/api/deck/open", { id }),
  add: (id: string, name: string, qty = 1) => api<DeckPayload>("/api/deck/add", { id, name, qty }),
  qty: (id: string, name: string, qty: number) => api<DeckPayload>("/api/deck/qty", { id, name, qty }),
  tags: (id: string, name: string, tags: string[]) => api<DeckPayload>("/api/deck/tags", { id, name, tags }),
  rename: (id: string, name: string) => api<DeckPayload>("/api/deck/rename", { id, name }),
  commander: (id: string, names: string[]) => api<DeckPayload>("/api/deck/commander", { id, names }),
  importList: (id: string, text: string) => api<DeckPayload>("/api/deck/import", { id, text }),
  line: (id: string, line: string, name?: string) => api<DeckPayload>("/api/deck/line", { id, line, name }),
  remove: (id: string) => api<{ decks: DeckSummary[] }>("/api/deck/delete", { id }),
  cards: (q: string) => api<{ results: FoundCard[] }>(`/api/cardsearch?q=${encodeURIComponent(q)}`),
  commanders: (q: string) => api<{ results: FoundCard[] }>(`/api/search?q=${encodeURIComponent(q)}`),
}
