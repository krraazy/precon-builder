import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react"

import { deckApi, type DeckPayload, type NewDeck } from "@/api/deck"
import { sampleDeck } from "@/mocks/deck"

import { toDeck, type DeckView } from "./view"

const KEY = "one-shot-hand-deck"

type DeckState = {
  /** What the page draws: the open deck, or the sample one until the player starts a deck. */
  deck: DeckView
  /** False while the sample deck is showing: nothing on the page can change it. */
  live: boolean
  busy: boolean
  error: string
  clearError: () => void
  /** The "Your decks" dialog: start a deck or open one. */
  asking: boolean
  ask: (open: boolean) => void
  create: (form: NewDeck) => Promise<boolean>
  open: (id: string) => Promise<boolean>
  /** The open deck was deleted: back to the sample. */
  close: () => void
  add: (name: string, qty?: number) => Promise<boolean>
  setQty: (name: string, qty: number) => Promise<boolean>
  setTags: (name: string, tags: string[]) => Promise<boolean>
  rename: (name: string) => Promise<boolean>
  setCommanders: (names: string[]) => Promise<boolean>
  importList: (text: string) => Promise<boolean>
  settle: (line: string, name?: string) => Promise<boolean>
}

const DeckContext = createContext<DeckState | null>(null)
const sample = toDeck(sampleDeck, false)

const remember = (id: string | null) => {
  try {
    if (id) localStorage.setItem(KEY, id)
    else localStorage.removeItem(KEY)
  } catch {
    // No storage here: the deck is still saved by the app and listed under "Your decks".
  }
}

/** One deck at a time. Every change is sent to the app, which saves it and answers with the whole deck again. */
export function DeckProvider({ children }: { children: ReactNode }) {
  const [payload, setPayload] = useState<DeckPayload | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState("")
  const [asking, setAsking] = useState(false)
  const id = useRef<string | null>(null)

  const run = useCallback(async (call: () => Promise<DeckPayload>, quiet = false) => {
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

  // Pick up the deck this browser had open. Without the app (the hosted preview) the sample stays.
  useEffect(() => {
    let last: string | null = null
    try {
      last = localStorage.getItem(KEY)
    } catch {
      // No storage: start from the sample.
    }
    if (last) void run(() => deckApi.open(last), true)
  }, [run])

  const value = useMemo<DeckState>(() => {
    const change = (call: (id: string) => Promise<DeckPayload>) => (id.current ? run(() => call(id.current as string)) : Promise.resolve(false))
    return {
      deck: payload ? toDeck(payload, true) : sample,
      live: !!payload,
      busy,
      error,
      clearError: () => setError(""),
      asking,
      ask: setAsking,
      create: (form) => run(() => deckApi.create(form)),
      open: (deckId) => run(() => deckApi.open(deckId)),
      close: () => {
        id.current = null
        remember(null)
        setPayload(null)
      },
      add: (name, qty) => change((i) => deckApi.add(i, name, qty)),
      setQty: (name, qty) => change((i) => deckApi.qty(i, name, qty)),
      setTags: (name, tags) => change((i) => deckApi.tags(i, name, tags)),
      rename: (name) => change((i) => deckApi.rename(i, name)),
      setCommanders: (names) => change((i) => deckApi.commander(i, names)),
      importList: (text) => change((i) => deckApi.importList(i, text)),
      settle: (line, name) => change((i) => deckApi.line(i, line, name)),
    }
  }, [payload, busy, error, asking, run])

  return <DeckContext.Provider value={value}>{children}</DeckContext.Provider>
}

export function useDeck() {
  const value = useContext(DeckContext)
  if (!value) throw new Error("useDeck needs a DeckProvider above it")
  return value
}
