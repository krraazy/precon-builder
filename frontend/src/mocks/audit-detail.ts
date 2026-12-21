// The shapes for the parts of the audit beside the categories: how it was set up, where each target comes from, the
// curve, the bracket rules, cards to confirm and the stress tests (screens/audit/view.ts makes them from the payload).
import type { Status } from "./audit"

export type DetailMetric = { key: string; label: string; value: string; aim: string; status: Status; said: string; why: string[]; odds: string; note: string; cards: number }
export type Zone = { span: string; have: string; aim: string; status: Status }
/** Draw odds from the land count: plain counting by the app (pcb/odds.py), never a target. */
export type LandOdds = { lands: number; library: number; hand: { lands: number; pct: number }[]; keepable: number; average: number; drops: { turn: number; pct: number }[] }
export type AuditDetail = {
  dials: { profile?: string; roleKey?: string; primer: string; commanderCost: number; role: string; style: string; bracket: number; bracketName: string; winTurn: string; module: string; turns: { turn: string; do: string }[] }
  detail: Record<string, { why: string[]; note: string; odds: string; zones: Zone[] }>
  also: Record<string, DetailMetric[]>
  curve: { piles: { mv: string; have: number; ideal: number; crowded: boolean; cards: string[] }[]; notes: DetailMetric[]; odds: LandOdds | null }
  rules: DetailMetric[]
  brackets: { key: string; label: string; have: string; aims: string[]; off: boolean[] }[]
  confirm: { name: string; decides: boolean; ask: string; why: string; jobKey?: string }[]
  tests: { key: string; title: string; question: string; numbers: { label: string; value: string; aim: string }[]; result?: "holds" | "fails" | null }[]
}
