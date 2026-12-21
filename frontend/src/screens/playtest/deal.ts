import type { Game, Seat, TableCard } from "./types"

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

/** Sits one deck down at an empty table on turn 1: the commander in the command zone, the rest shuffled, seven in
 *  hand. Nothing here knows the rules; it only lays the cards out. */
export function deal(deck: string, list: TestCard[], id = "s1"): Game {
  const copies: TableCard[] = list.flatMap((c, n) =>
    Array.from({ length: c.qty }, (_, i) => ({ id: `${id}-${n}-${i}`, name: c.name, typeLine: c.typeLine, image: c.image, commander: c.commander || undefined, mv: c.mv, pt: c.pt || undefined })),
  )
  const command = copies.filter((c) => c.commander)
  const pile = shuffled(copies.filter((c) => !c.commander))
  const seat: Seat = {
    id,
    player: "You",
    commander: command.map((c) => c.name).join(" + ") || deck,
    life: 40,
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
  return { turn: 1, active: id, viewing: id, phase: "Main 1", seats: [seat], log: [] }
}
