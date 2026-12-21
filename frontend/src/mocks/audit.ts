// The shapes the audit screens draw (screens/audit/view.ts makes them from the app's payload). The sample audit itself
// is a real payload in audit-payload.ts. The tags on audit cards are the Core Engine's own: they belong to the audit,
// never to the builder.

export type Status = "ok" | "low" | "high"

export type Metric = {
  key: string
  label: string
  value: string
  number: number | null
  aim: string
  low: number | null
  high: number | null
  status: Status
  said: string
  odds: string
}

export type Finding = { key: string; text: string; risk: string; blocks: boolean; kept?: boolean; reason?: string; canKeep?: boolean; canFix?: boolean }

export type AuditCard = { name: string; qty: number; counts: string; mv: number; type: string; tags: string[]; unsure: boolean }

export type Category = {
  key: string
  title: string
  about: string
  main: Metric
  mvTarget: string
  byMv: { mv: string; cards: number }[]
  subs: Metric[]
  findings: Finding[]
  cards: AuditCard[]
}

/** What the audit counts a card as. `sure` is false while the audit is guessing and the player's answer decides. */
export type Job = { key: string; label: string; why: string; sure: boolean }

/** One card of the audited deck, for the Cards tab. */
export type ListedCard = {
  name: string
  qty: number
  mv: number
  type: string
  typeLine: string
  cost: string
  text: string
  image: string
  price: number | null
  commander: boolean
  jobs: Job[]
}

