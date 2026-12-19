import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react"

import { deckApi, type BuildForm, type DeckPayload } from "@/api/deck"
import { deck as sampleDeck } from "@/mocks/deck"

import { toDeck, type DeckView } from "./view"

const KEY = "one-shot-deck"

type DeckState = {
  /** What the page draws: the open deck, or the sample one until a deck is built. */
  deck: DeckView
  live: boolean
  busy: boolean
  error: string
  clearError: () => void
  /** The "Build a deck" dialog. */
  asking: boolean
  ask: (open: boolean) => void
  build: (form: BuildForm) => Promise<boolean>
  open: (revId: string) => Promise<boolean>
  swap: (old: string, next: string, tag: string) => Promise<boolean>
  undo: (name: string) => Promise<boolean>
  save: () => Promise<boolean>
}

const DeckContext = createContext<DeckState | null>(null)
const sample: DeckView = { ...sampleDeck, name: sampleDeck.commander.name }

/** One deck at a time. Every change is sent to the builder, which answers with the whole deck again. */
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
      id.current = next.build_id
      try {
        if (next.revision) localStorage.setItem(KEY, next.revision.rev_id)
      } catch {
        // No storage here: the deck is still saved by the app and listed under "Saved decks".
      }
      setPayload(next)
      return true
    } catch (e) {
      if (!quiet) setError(e instanceof Error ? e.message : "Something went wrong.")
      return false
    } finally {
      setBusy(false)
    }
  }, [])

  // Pick up the deck this browser had open, as it was last saved. Without the app the sample stays.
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
      deck: payload ? toDeck(payload) : sample,
      live: !!payload,
      busy,
      error,
      clearError: () => setError(""),
      asking,
      ask: setAsking,
      build: (form) => run(() => deckApi.build(form)),
      open: (revId) => run(() => deckApi.open(revId)),
      swap: (old, next, tag) => change((i) => deckApi.swap(i, old, next, tag)),
      undo: (name) => change((i) => deckApi.undo(i, name)),
      save: () => change((i) => deckApi.save(i)),
    }
  }, [payload, busy, error, asking, run])

  return <DeckContext.Provider value={value}>{children}</DeckContext.Provider>
}

export function useDeck() {
  const value = useContext(DeckContext)
  if (!value) throw new Error("useDeck needs a DeckProvider above it")
  return value
}
