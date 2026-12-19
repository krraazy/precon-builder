// Turns the builder's deck payload into the shapes the deck page draws. The sample deck in src/mocks has the same
// shapes. Nothing is picked or counted here; a card's reasons are only split into lines and numbered rows.
import { proxied } from "@/api/client"
import type { DeckPayload, RawAlternative, RawCardSummary, RawEntry } from "@/api/deck"
import type { Comparison, CurveRow, DeckCard } from "@/mocks/deck"

export type DeckView = {
  id?: string
  name: string
  unsaved?: boolean
  decklist?: string
  commander: Omit<DeckCard, "job">
  colors: string
  theme: string
  bracket: number
  cards: (DeckCard & { canUndo?: boolean; replaced?: string | null })[]
  curve: CurveRow[]
  comparison: Comparison[]
}

const JOBS: Record<string, string> = { land: "Lands", ramp: "Ramp", draw: "Card draw", removal: "Removal", wipe: "Board wipes", protection: "Protection", tutor: "Tutors", synergy: "Theme" }
const capital = (text: string) => text.charAt(0).toUpperCase() + text.slice(1)
const firstType = (typeLine: string) => {
  const front = typeLine.split("—")[0]
  return ["Land", "Creature", "Planeswalker", "Battle", "Artifact", "Enchantment", "Instant", "Sorcery"].find((t) => front.includes(t)) ?? "Other"
}

/** The builder's one-line reason, split up: plain-words reasons (top three), and each percentage on its own row. */
export function explain(why: string, commander: string) {
  const reasons: string[] = []
  const stats: { label: string; value: string; share: number }[] = []
  const stat = (label: string, pct: number, signed = false) => stats.push({ label, value: `${signed && pct > 0 ? "+" : ""}${pct}%`, share: Math.min(1, Math.max(0, pct / 100)) })
  for (const part of why.split(/;\s*|\.\s+(?=[A-Z])/).map((p) => p.trim().replace(/\.$/, "")).filter(Boolean)) {
    let m: RegExpMatchArray | null
    if ((m = part.match(/^WotC auto-include: in (\d+)% of modern precons in these colors/i))) {
      stat("Modern Wizards precons in these colors that run it", Number(m[1]))
      reasons.push("Wizards puts it in nearly every precon")
    } else if ((m = part.match(/^WotC staple: in (\d+)% of modern precons/i))) {
      stat("Modern Wizards precons that run it", Number(m[1]))
      reasons.push("A Wizards staple")
    } else if ((m = part.match(/^in (\d+)% of Bracket-(\d) decks/i))) stat(`Bracket ${m[2]} decks that run it`, Number(m[1]))
    else if ((m = part.match(/^EDHREC synergy ([+-]?[\d.]+)/i))) stat(`More common with ${commander} than elsewhere`, Math.round(Number(m[1]) * 100), true)
    else if ((m = part.match(/^(\d+)% of (.+)-theme decks/i))) stat(`${capital(m[2])} decks that run it`, Number(m[1]))
    else if (/^text matches commander's mechanics/i.test(part)) reasons.push("Its text matches what the commander does")
    else reasons.push(capital(part))
  }
  return { reasons: reasons.slice(0, 3), stats }
}

// A starting set of tags, suggested from the builder's own reason. They are the player's from then on.
const LEVERS: Record<string, string> = { enable: "Enabler", grow: "Amplifier", cash_in: "Payoff", second_axis: "Second clock", legendary: "Commander fit" }
function suggest(entry: RawEntry) {
  const tags: string[] = []
  if (entry.lever && LEVERS[entry.lever]) tags.push(LEVERS[entry.lever])
  if (/hidden gem/i.test(entry.why)) tags.push("Hidden gem")
  if (/a fellow /i.test(entry.why)) tags.push("Tribe")
  if (/from the same set/i.test(entry.why)) tags.push("Flavor")
  if (/^WotC|WotC staple/i.test(entry.why)) tags.push("Staple")
  if (/^basic land/i.test(entry.why)) tags.push("Mana base")
  return tags
}

const summary = (c: RawCardSummary) => ({
  name: c.name,
  manaCost: c.mana_cost,
  mv: Math.round(c.cmc),
  typeLine: c.type_line,
  type: firstType(c.type_line),
  text: c.oracle_text,
  pt: c.pt,
  price: c.price,
  image: c.image ? proxied(c.image) : null,
})

export const toSwap = (alt: RawAlternative, job: string): DeckCard => ({ ...summary(alt), job, why: alt.why, source: alt.tag })

export function toDeck(p: DeckPayload): DeckView {
  const commander = p.info.commander
  const short = commander.name.split(",")[0]
  return {
    id: p.build_id,
    name: p.revision?.name ?? commander.name,
    unsaved: !!p.revision?.unsaved,
    decklist: p.decklist,
    commander: summary(commander),
    colors: p.info.color_identity,
    theme: p.theme ?? "",
    bracket: p.bracket,
    cards: p.deck.map((e) => ({
      name: e.name,
      manaCost: e.mana_cost,
      mv: e.mv,
      typeLine: e.type_line,
      type: e.type,
      text: e.oracle_text,
      pt: e.pt,
      price: e.price,
      image: e.image ? proxied(e.image) : null,
      job: JOBS[e.slot] ?? capital(e.slot),
      qty: e.qty,
      why: e.why,
      ...explain(e.why, short),
      tags: suggest(e),
      source: e.tag,
      canUndo: e.can_undo,
      replaced: e.replaced,
    })),
    curve: p.report.curve.map((row, i, all) => ({ mv: i === all.length - 1 ? `${row.mv}+` : String(row.mv), deck: row.count, precon: Math.round(row.target) })),
    comparison: p.report.comparison.map((row) => ({ metric: row.metric, value: row.value, low: row.precon_range[0], high: row.precon_range[1], median: row.precon_median, flag: row.flag })),
  }
}
