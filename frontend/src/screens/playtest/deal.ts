import type { Game, Rules, Seat, TableCard } from "./types"

/** One line of a deck handed to the table: the builder and the audit both send these. */
export type TestCard = { name: string; qty: number; typeLine: string; image: string | null; commander: boolean; mv?: number; /** Printed power and toughness, as "2/4". */ pt?: string | null }

/** Any order, each as likely as the next (Fisher-Yates). */
export const shuffled = <T,>(cards: T[]) => {
  const pile = [...cards]
  for (let i = pile.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[pile[i], pile[j]] = [pile[j], pile[i]]
  }
  return pile
}

/** A deck ready to sit down at the table: from the player's saved decks, the deck they audited, Test Deck, the
 *  sample, or a seat of the game on the table. `key` says which, so a picker can show it as chosen. */
export type ReadyDeck = { key: string; name: string; image: string | null; cards: TestCard[] }

export const RULES: Rules = { life: 40, mulligan: "commander" }

/** The picture a deck shows by: its first commander's, or else its first card's. */
export const coverOf = (cards: TestCard[]) => (cards.find((c) => c.commander && c.image) ?? cards.find((c) => c.image))?.image ?? null

/** The deck a seat at the table plays, gathered back from every pile (tokens left out), to deal it again. */
export function deckOf(seat: Seat): ReadyDeck {
  const lines = new Map<string, TestCard>()
  for (const c of Object.values(seat.zones).flat()) {
    if (c.token) continue
    const key = `${c.commander ? "1" : "0"}${c.name}`
    const line = lines.get(key)
    if (line) line.qty += 1
    else lines.set(key, { name: c.name, qty: 1, typeLine: c.typeLine, image: c.image, commander: !!c.commander, mv: c.mv, pt: c.pt })
  }
  const cards = [...lines.values()].sort((a, b) => Number(b.commander) - Number(a.commander))
  return { key: `seat:${seat.id}`, name: seat.deck ?? seat.commander, image: coverOf(cards), cards }
}

/** One deck at its seat on turn 1: the commander in the command zone, the rest shuffled, seven in hand. Nothing here
 *  knows the rules; it only lays the cards out. */
export function sit(deck: string, list: TestCard[], id: string, player: string, life = 40): Seat {
  const copies: TableCard[] = list.flatMap((c, n) =>
    Array.from({ length: c.qty }, (_, i) => ({ id: `${id}-${n}-${i}`, name: c.name, typeLine: c.typeLine, image: c.image, commander: c.commander || undefined, mv: c.mv, pt: c.pt || undefined })),
  )
  const command = copies.filter((c) => c.commander)
  const pile = shuffled(copies.filter((c) => !c.commander))
  return {
    id,
    player,
    deck,
    commander: command.map((c) => c.name).join(" + ") || deck,
    life,
    poison: 0,
    energy: 0,
    experience: 0,
    storm: 0,
    mana: { W: 0, U: 0, B: 0, R: 0, G: 0, C: 0 },
    casts: 0,
    commanderDamage: {},
    opening: true,
    mulligans: 0,
    zones: { command, hand: pile.slice(0, 7), library: pile.slice(7), battlefield: [], graveyard: [], exile: [] },
  }
}

/** A new game for up to four decks, all played by the player: Player 1 sits first and starts. */
export function table(decks: ReadyDeck[], rules: Rules): Game {
  const seats = decks.map((d, i) => sit(d.name, d.cards, `s${i + 1}`, `Player ${i + 1}`, rules.life))
  return { started: Date.now(), rules, turn: 1, active: seats[0].id, viewing: seats[0].id, phase: "Main 1", seats, log: [] }
}
