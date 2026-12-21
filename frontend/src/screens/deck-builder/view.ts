// Turns the app's deck page into the shapes the Decks screen draws. Nothing is counted here.
import { proxied } from "@/api/client"
import type { DeckPayload, RawCard } from "@/api/deck"

export type DeckCard = {
  name: string
  manaCost: string
  mv: number
  typeLine: string
  type: string
  text: string
  pt: string | null
  price: number | null
  image: string | null
  artist: string | null
  link: string | null
  canLead: boolean
  qty: number
  /** The player's own tags. */
  tags: string[]
  /** What breaks a rule of the format: "colors", "copies", "banned", "unknown". */
  flags: string[]
  commander: boolean
  /** In the deck, or in the Considering pile beside it. */
  considering: boolean
  /** The art the player picked ("C21 263"), when they picked one. */
  printing: string | null
}

export type DeckView = Omit<DeckPayload, "cards" | "commanders" | "considering"> & {
  commanders: DeckCard[]
  /** The commanders first, then the rest. */
  cards: DeckCard[]
  considering: DeckCard[]
}

export const FLAGS: Record<string, string> = {
  colors: "Outside the commander's colors",
  copies: "More than one copy",
  banned: "Not legal in Commander",
  unknown: "Not in the card list any more",
}

/** The sample deck's art comes straight from Scryfall (or from copies beside a hosted preview); a live deck's
 *  comes through the app's cache. */
export function toDeck(p: DeckPayload, live: boolean): DeckView {
  const face = (c: RawCard) => ({
    name: c.name,
    manaCost: c.mana_cost,
    mv: c.mv,
    typeLine: c.type_line,
    type: c.type,
    text: c.oracle_text,
    pt: c.pt,
    price: c.price,
    image: c.image ? (live ? proxied(c.image) : c.image) : null,
    artist: c.artist ?? null,
    link: c.scryfall_uri,
    canLead: c.can_lead,
    printing: p.printings[c.name] ? `${p.printings[c.name].set} ${p.printings[c.name].number}` : null,
  })
  const commanders = p.commanders.map((c) => ({ ...face(c), qty: 1, tags: [], flags: [], commander: true, considering: false }))
  const rest = (list: DeckPayload["cards"], considering: boolean) => list.map((c) => ({ ...face(c), qty: c.qty, tags: c.tags, flags: c.flags, commander: false, considering }))
  return { ...p, commanders, cards: [...commanders, ...rest(p.cards, false)], considering: rest(p.considering, true) }
}
