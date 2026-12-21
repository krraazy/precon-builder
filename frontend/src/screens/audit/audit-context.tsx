import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react"

import { proxied } from "@/api/client"
import { auditApi, type AuditPayload, type AuditSettings, type StartForm } from "@/api/audit"
import type { AuditDetail } from "@/mocks/audit-detail"
import { sampleAudit } from "@/mocks/audit-payload"
import type { TestCard } from "@/screens/playtest/deal"

import { toView, type AuditView } from "./view"

const KEY = "one-shot-audit"

type AuditState = {
  /** What the screen draws: the open audit, or the sample one until a deck is audited. */
  audit: AuditView
  detail: AuditDetail
  /** False while the sample audit is showing: nothing on the page can change it. */
  live: boolean
  settings: AuditSettings | null
  /** The audited deck's cards, for the playtest table. None while the sample audit shows. */
  list: TestCard[] | null
  busy: boolean
  error: string
  clearError: () => void
  /** The "Audit a deck" dialog. */
  asking: boolean
  /** `text` is a decklist to start the dialog with (from "Audit this deck"). */
  ask: (open: boolean, text?: string) => void
  draft: string
  /** The finding whose swap ideas are open, by key. */
  fixing: string | null
  fix: (key: string | null) => void
  start: (form: StartForm) => Promise<boolean>
  open: (id: string) => Promise<boolean>
  swap: (cut: string | null, add: string | null) => Promise<boolean>
  undo: () => Promise<boolean>
  keep: (key: string, keep: boolean, reason?: string) => Promise<boolean>
  /** Yes, no, or null to take the answer back. Kept for every later audit. */
  answer: (card: string, jobKey: string, value: boolean | null) => Promise<boolean>
  test: (key: string, result: "holds" | "fails" | null) => Promise<boolean>
  saveSettings: (settings: AuditSettings) => Promise<boolean>
}

const AuditContext = createContext<AuditState | null>(null)
const sample = toView(sampleAudit)

const remember = (id: string) => {
  try {
    localStorage.setItem(KEY, id)
  } catch {
    // No storage here: the audit is still saved by the app and listed under "Saved audits".
  }
}

/** One audit at a time. Every change is sent to the app, which answers with the whole audit again. */
export function AuditProvider({ children }: { children: ReactNode }) {
  const [payload, setPayload] = useState<AuditPayload | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState("")
  const [asking, setAsking] = useState(false)
  const [draft, setDraft] = useState("")
  const [fixing, setFixing] = useState<string | null>(null)
  const id = useRef<string | null>(null)

  const run = useCallback(async (call: () => Promise<AuditPayload>, quiet = false) => {
    setBusy(true)
    if (!quiet) setError("")
    try {
      const next = await call()
      id.current = next.id
      remember(next.id)
      setPayload(next)
      return true
    } catch (e) {
      if (!quiet) setError(e instanceof Error ? e.message : "Something went wrong.")
      return false
    } finally {
      setBusy(false)
    }
  }, [])

  // Pick up the audit this browser had open. Without the app (the hosted preview) the sample stays.
  useEffect(() => {
    let last: string | null = null
    try {
      last = localStorage.getItem(KEY)
    } catch {
      // No storage: start from the sample.
    }
    if (last) void run(() => auditApi.open(last), true)
  }, [run])

  const value = useMemo<AuditState>(() => {
    const view = payload ? toView(payload) : null
    const change = (call: (id: string) => Promise<AuditPayload>) => (id.current ? run(() => call(id.current as string)) : Promise.resolve(false))
    return {
      audit: view?.audit ?? { ...sample.audit, id: undefined },
      detail: view?.detail ?? sample.detail,
      live: !!payload,
      settings: payload?.settings ?? null,
      list: payload
        ? Object.values(payload.cards).map((c) => ({ name: c.name, qty: c.qty, typeLine: c.type_line, image: c.image ? proxied(c.image) : null, artist: c.artist ?? null, commander: payload.commanders.includes(c.name), mv: c.mv, pt: c.pt }))
        : null,
      busy,
      error,
      clearError: () => setError(""),
      asking,
      ask: (open, text) => {
        setDraft(open ? (text ?? "") : "")
        setAsking(open)
      },
      draft,
      fixing,
      fix: setFixing,
      start: (form) => run(() => auditApi.start(form)),
      open: (auditId) => run(() => auditApi.open(auditId)),
      swap: (cut, add) => change((i) => auditApi.swap(i, cut, add)),
      undo: () => change((i) => auditApi.undo(i)),
      keep: (key, keep, reason) => change((i) => auditApi.keep(i, key, keep, reason)),
      answer: (card, jobKey, answer) => change((i) => auditApi.tag(i, card, jobKey, answer)),
      test: (key, result) => change((i) => auditApi.test(i, key, result)),
      saveSettings: (settings) => change((i) => auditApi.settings(i, settings)),
    }
  }, [payload, busy, error, asking, draft, fixing, run])

  return <AuditContext.Provider value={value}>{children}</AuditContext.Provider>
}

export function useAudit() {
  const value = useContext(AuditContext)
  if (!value) throw new Error("useAudit needs an AuditProvider above it")
  return value
}
