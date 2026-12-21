// The audit page payload, as pcb/audit/page.py sends it. The app does all the counting: this file only names fields.
import type { LandOdds } from "@/mocks/audit-detail"

import { api } from "./client"

export type RawStatus = "ON" | "LOW" | "HIGH"
export type RawZone = { key: string; span: string; have: string; aim: string; status: RawStatus; said: string; label: string }
export type RawMetric = {
  key: string
  label: string
  value: string
  aim: string
  status: RawStatus
  said: string
  why: string[]
  by_mv: number[]
  mv_target: string
  zones: RawZone[]
  odds: string
  note: string
  cards: { name: string; why: string }[]
}
export type RawFinding = { kind: string; group: "fix" | "look" | "kept"; key: string; text: string; risk: string; can_keep: boolean; can_fix: boolean; reason: string }
export type RawJob = { key: string; label: string; why: string; sure: boolean; ask?: string }
export type RawCard = { name: string; qty: number; mv: number; cost: string; image: string; artist?: string | null; text: string; type: string; type_line: string; price: number | null; pt?: string | null; jobs: RawJob[] }
export type AuditSettings = { bracket: number; role: string | null; module: string | null; profile: string; ladder: string; overlap: Record<string, unknown> }
export type AuditPayload = {
  id: string
  name: string
  commanders: string[]
  primer: string
  can_undo: boolean
  settings: AuditSettings
  archetype: { name: string } | null
  verdict: { state: "no" | "you" | "watch" | "yes"; headline: string; could_change: string[] }
  findings: RawFinding[]
  curve: { commander_mv: number; notes: RawMetric[]; odds?: LandOdds | null; piles: { mv: number; label: string; have: number; ideal: number; crowded: boolean; cards?: string[] }[] }
  turns: { turn: string; do: string }[]
  categories: { key: string; title: string; about: string; main: RawMetric; subs: RawMetric[]; also: RawMetric[] }[]
  brackets: Record<string, { aim: string; over: boolean; short: boolean }[]>
  tests: { key: string; title: string; question: string; numbers: string[]; result: "holds" | "fails" | null; note: string }[]
  rules: RawMetric[]
  confirm: { name: string; decides: boolean; jobs: RawJob[] }[]
  cards: Record<string, RawCard>
  /** Every job a card can be counted as in this audit (keys), and the words for each. */
  jobs_here?: string[]
  job_names?: Record<string, string>
  /** The audited list as text, with every swap made so far. */
  decklist?: string
  changes: unknown[]
}
export type SavedAudit = { id: string; name: string; commander: string; bracket: number; updated: number; changes: number }
export type Effect = { key: string; label: string; before: string; after: string; change: "better" | "worse" | "same"; said: string; aim: string }
export type Idea = {
  cut: string | null
  add: string | null
  effects: Effect[]
  curve: string
  clean: boolean
  flavor: string
  price: number | null
  combos_checked: boolean
  /** Where the idea comes from: how much the card is played, what the audit counts it as and how it knows. */
  why?: string[]
  add_card: { name: string; mana_cost: string; type_line: string; image: string; oracle_text: string } | null
}
export type StartForm = { text: string; commander: string; bracket: number; role: string; profile: string }

export const auditApi = {
  start: (form: StartForm) => api<AuditPayload>("/api/audit/start", { ...form, commander: form.commander || undefined }),
  open: (id: string) => api<AuditPayload>("/api/audit/open", { id }),
  list: () => api<{ audits: SavedAudit[] }>("/api/audits"),
  swap: (id: string, cut: string | null, add: string | null) => api<AuditPayload>("/api/audit/swap", { id, cut, add }),
  undo: (id: string) => api<AuditPayload>("/api/audit/undo", { id }),
  keep: (id: string, key: string, keep: boolean, reason = "") => api<AuditPayload>("/api/audit/keep", { id, key, keep, reason }),
  tag: (id: string, card: string, key: string, value: boolean | null) => api<AuditPayload>("/api/audit/tag", { id, card, key, value }),
  test: (id: string, key: string, result: "holds" | "fails" | null) => api<AuditPayload>("/api/audit/test", { id, key, result, note: "" }),
  /** Send every setting: the app replaces them all. */
  settings: (id: string, settings: AuditSettings) => api<AuditPayload>("/api/audit/settings", { id, ...settings }),
  ideas: (id: string, key: string) => api<{ ideas: Idea[] }>("/api/audit/ideas", { id, key }),
  report: (id: string) => api<{ text: string }>("/api/audit/report", { id }),
}
