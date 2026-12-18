// The deck page payload, as app.py's build_payload sends it. The builder does all the picking and counting.
import { api } from "./client"

export type RawCardSummary = { name: string; mana_cost: string; type_line: string; ci: string; image: string | null; cmc: number; oracle_text: string; price: number | null; pt: string | null }
export type RawEntry = {
  name: string
  qty: number
  slot: string
  mv: number
  type: string
  mana_cost: string
  image: string | null
  why: string
  tag: string
  lever: string | null
  replaced: string | null
  can_undo: boolean
  type_line: string
  oracle_text: string
  price: number | null
  pt: string | null
}
export type DeckPayload = {
  build_id: string
  info: { commander: RawCardSummary; color_identity: string }
  theme: string | null
  bracket: number
  deck: RawEntry[]
  report: {
    comparison: { metric: string; value: number; precon_median: number; precon_range: [number, number]; flag: "ok" | "low" | "high" }[]
    curve: { mv: number; count: number; target: number }[]
  }
  revision: { rev_id: string; name: string; unsaved: boolean } | null
  decklist: string
}
export type RawAlternative = RawCardSummary & { why: string; tag: string }
export type SavedDeck = { rev_id: string; name: string; commander: string; source: string; created: number; bracket: number }
export type BuildForm = { commander: string; bracket: number; creativity: number }

export const deckApi = {
  search: (q: string) => api<{ results: RawCardSummary[] }>(`/api/search?q=${encodeURIComponent(q)}`),
  build: (form: BuildForm) => api<DeckPayload>("/api/build", form),
  saved: () => api<{ groups: { commander: string; revisions: SavedDeck[] }[] }>("/api/revisions"),
  open: (revId: string) => api<DeckPayload>("/api/revisions/open", { rev_id: revId }),
  save: (buildId: string) => api<DeckPayload>("/api/revisions/save", { build_id: buildId }),
  alternatives: (buildId: string, name: string) => api<{ for: string; alternatives: RawAlternative[] }>("/api/alternatives", { build_id: buildId, name }),
  swap: (buildId: string, old: string, next: string, tag: string) => api<DeckPayload>("/api/swap", { build_id: buildId, old, new: next, tag }),
  undo: (buildId: string, name: string) => api<DeckPayload>("/api/swap/undo", { build_id: buildId, name }),
}
