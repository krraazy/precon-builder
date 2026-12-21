// Turns the app's audit payload into the shapes the audit screen draws. Nothing is counted here: every number, word
// and verdict comes from the payload. The sample audit in src/mocks has these same shapes.
import type { AuditPayload, RawMetric, RawStatus } from "@/api/audit"
import type { AuditCard, Category, Finding, ListedCard, Metric, Status } from "@/mocks/audit"
import type { AuditDetail, DetailMetric } from "@/mocks/audit-detail"

export type AuditView = {
  id?: string
  canUndo?: boolean
  deck: string
  bracket: number
  verdict: { signedOff: boolean; headline: string }
  counts: { fix: number; watch: number; confirm: number }
  categories: Category[]
  other: Finding[]
  rules: Metric[]
  /** Every card of the deck with what the audit counts it as, the commanders first. */
  cards: ListedCard[]
  /** The jobs a card can be given in this audit: [key, words]. */
  jobs: [string, string][]
  /** The audited list as text, with every swap made so far. */
  decklist: string
}

// Words for the three setup choices, as the app's own pages say them (pcb/audit/page.py ROLE and WINS, primer A3).
export const ROLES: [string, string][] = [
  ["accelerator", "Your commander speeds the deck up"],
  ["payoff", "Your commander is the finisher"],
  ["core_engine", "The deck needs your commander in play"],
]
export const PLANS: [string, string][] = [
  ["P1", "an engine or a theme"],
  ["P2", "fast attackers or burn"],
  ["P3", "big mana and big spells"],
  ["P4", "lots of instants and sorceries"],
  ["P5", "control or mill"],
  ["P6", "one big attacker"],
  ["P7", "a combo"],
]
export const BRACKETS: [number, string, string][] = [
  [1, "Exhibition", "10 or later"],
  [2, "Battlecruiser", "8 to 10"],
  [3, "Clash", "7 to 8"],
  [4, "High-Power", "4 to 6"],
]

const status = (s: RawStatus): Status => (s === "LOW" ? "low" : s === "HIGH" ? "high" : "ok")
const numbers = (text: string) => (text.match(/[\d.]+/g) ?? []).map(Number)

function metric(m: RawMetric): Metric {
  const aim = numbers(m.aim)
  const have = parseFloat(m.value)
  return {
    key: m.key,
    label: m.label,
    value: m.value,
    number: Number.isNaN(have) ? null : have,
    aim: m.aim,
    low: aim.length ? aim[0] : null,
    high: aim.length ? aim[aim.length - 1] : null,
    status: status(m.status),
    said: m.said,
    odds: m.odds,
  }
}

const detailMetric = (m: RawMetric): DetailMetric => ({
  key: m.key,
  label: m.label,
  value: m.value,
  aim: m.aim,
  status: status(m.status),
  said: m.said,
  why: m.why,
  odds: m.odds,
  note: m.note,
  cards: m.cards.length,
})

const MV = ["1", "2", "3", "4", "5", "6+"]

export function toView(p: AuditPayload): { audit: AuditView; detail: AuditDetail } {
  const every: RawMetric[] = [...p.categories.flatMap((c) => [c.main, ...c.subs, ...c.also]), ...p.curve.notes, ...p.rules]
  const byKey = new Map(every.map((m) => [m.key, m]))
  const finding = (f: AuditPayload["findings"][number]): Finding => ({
    key: f.key,
    text: f.text,
    risk: f.risk,
    blocks: f.group === "fix",
    kept: f.group === "kept",
    reason: f.reason,
    canKeep: f.can_keep,
    canFix: f.can_fix,
  })

  const placed = new Set<string>()
  const categories: Category[] = p.categories.map((c) => {
    const keys = new Set([c.main, ...c.subs, ...c.also].flatMap((m) => [m.key, ...m.zones.map((z) => z.key)]))
    const findings = p.findings.filter((f) => keys.has(f.key) && !placed.has(f.key))
    findings.forEach((f) => placed.add(f.key))
    const cards: AuditCard[] = c.main.cards.map((entry) => {
      // Basic lands arrive as "10 Island".
      const name = p.cards[entry.name] ? entry.name : entry.name.replace(/^\d+ /, "")
      const card = p.cards[name]
      return {
        name,
        qty: card?.qty ?? 1,
        counts: entry.why,
        mv: card?.mv ?? 0,
        type: card?.type ?? "",
        tags: (card?.jobs ?? []).map((job) => job.label),
        unsure: (card?.jobs ?? []).some((job) => !job.sure),
      }
    })
    return {
      key: c.key,
      title: c.title,
      about: c.about,
      main: metric(c.main),
      mvTarget: c.main.mv_target,
      byMv: c.main.by_mv.length ? c.main.by_mv.map((n, i) => ({ mv: MV[i] ?? String(i + 1), cards: n })) : [],
      subs: c.subs.map(metric),
      findings: findings.map(finding),
      cards,
    }
  })

  const detail: AuditDetail["detail"] = {}
  for (const m of every) detail[m.key] = { why: m.why, note: m.note, odds: m.odds, zones: m.zones.map((z) => ({ span: z.span, have: z.have, aim: z.aim, status: status(z.status) })) }

  const bracket = BRACKETS.find(([n]) => n === p.settings.bracket)
  return {
    audit: {
      id: p.id,
      canUndo: p.can_undo,
      deck: p.name,
      bracket: p.settings.bracket,
      verdict: { signedOff: p.verdict.state === "yes" || p.verdict.state === "watch", headline: p.verdict.headline },
      counts: {
        fix: p.findings.filter((f) => f.group === "fix").length,
        watch: p.findings.filter((f) => f.group === "look").length,
        confirm: p.confirm.length,
      },
      categories,
      other: p.findings.filter((f) => !placed.has(f.key)).map(finding),
      rules: p.rules.map(metric),
      cards: Object.values(p.cards)
        .map((c) => ({ name: c.name, qty: c.qty, mv: c.mv, type: c.type, typeLine: c.type_line, cost: c.cost, text: c.text, image: c.image, price: c.price, commander: p.commanders.includes(c.name), jobs: c.jobs }))
        .sort((a, b) => Number(b.commander) - Number(a.commander)),
      jobs: (p.jobs_here ?? []).map((key): [string, string] => [key, p.job_names?.[key] ?? key]).sort((a, b) => a[1].localeCompare(b[1])),
      decklist: p.decklist ?? "",
    },
    detail: {
      dials: {
        primer: p.primer,
        profile: p.settings.profile,
        roleKey: p.settings.role ?? "",
        commanderCost: p.curve.commander_mv,
        role: ROLES.find(([key]) => key === p.settings.role)?.[1] ?? "Set by the archetype",
        style: `Wins with ${PLANS.find(([key]) => key === p.settings.profile)?.[1] ?? "an engine or a theme"}`,
        bracket: p.settings.bracket,
        bracketName: bracket?.[1] ?? "",
        winTurn: bracket?.[2] ?? "",
        module: p.archetype?.name ?? "None attached",
        turns: p.turns,
      },
      detail,
      also: Object.fromEntries(p.categories.map((c) => [c.key, c.also.map(detailMetric)])),
      curve: {
        piles: p.curve.piles.map((pile) => ({ mv: pile.label, have: pile.have, ideal: pile.ideal, crowded: pile.crowded, cards: pile.cards ?? [] })),
        notes: p.curve.notes.map(detailMetric),
        odds: p.curve.odds ?? null,
      },
      rules: p.rules.map(detailMetric),
      brackets: Object.entries(p.brackets).map(([key, row]) => ({
        key,
        label: byKey.get(key)?.label ?? key,
        have: byKey.get(key)?.value ?? "",
        aims: row.map((cell) => cell.aim),
        off: row.map((cell) => cell.over || cell.short),
      })),
      confirm: p.confirm.flatMap((card) => card.jobs.map((job) => ({ name: card.name, decides: card.decides, ask: job.ask ?? job.label.toLowerCase(), why: job.why, jobKey: job.key }))),
      tests: p.tests.map((test) => ({
        key: test.key,
        title: test.title,
        question: test.question,
        result: test.result,
        numbers: test.numbers.flatMap((key) => {
          const m = byKey.get(key)
          return m ? [{ label: m.label, value: m.value, aim: m.aim }] : []
        }),
      })),
    },
  }
}
