import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react"

import { proxied } from "@/api/client"
import { deckApi, type Board, type DeckPayload, type DeckSummary, type NewDeck, type Printing } from "@/api/deck"
import { sampleDeck } from "@/mocks/deck"
import { sampleDecks } from "@/mocks/decks"

import { toDeck, type DeckView } from "./view"

const KEY = "one-shot-hand-deck"

/** What the New deck dialog is for: starting a deck, or importing a list as a new one. */
export type Asking = "new" | "import" | null

type DeckState = {
  /** What the page draws: the open deck, or the sample one until the player starts a deck. */
  deck: DeckView
  /** False while the sample deck is showing: nothing on the page can change it. */
  live: boolean
  busy: boolean
  error: string
  clearError: () => void
  /** The New deck / Import dialog. Either way the deck is a new one in My Decks: nothing there is replaced. */
  asking: Asking
  ask: (mode: Asking) => void
  /** My Decks: every deck the player has, the most recently changed first. The sample ones until the app answers. */
  decks: DeckSummary[]
  /** False while the sample decks show (the app can't be reached): nothing on them can be changed. */
  decksLive: boolean
  decksError: string
  loadDecks: () => Promise<void>
  renameDeck: (id: string, name: string) => Promise<boolean>
  removeDeck: (id: string) => Promise<boolean>
  create: (form: NewDeck) => Promise<boolean>
  open: (id: string) => Promise<boolean>
  /** The open deck's id, for a lookup that changes nothing (the art picker). */
  id: string | null
  add: (name: string, qty?: number, board?: Board) => Promise<boolean>
  /** Into the deck, or out to the Considering pile. */
  move: (name: string, to: Board) => Promise<boolean>
  undo: () => Promise<boolean>
  redo: () => Promise<boolean>
  /** The art for one card; nothing puts the usual art back. */
  setPrinting: (name: string, printing?: Printing) => Promise<boolean>
  setQty: (name: string, qty: number) => Promise<boolean>
  setTags: (name: string, tags: string[]) => Promise<boolean>
  /** Takes a note pinned from Game Logs off the deck. */
  unpin: (pin: string) => Promise<boolean>
  rename: (name: string) => Promise<boolean>
  setCommanders: (names: string[]) => Promise<boolean>
  importList: (text: string) => Promise<boolean>
  settle: (line: string, name?: string) => Promise<boolean>
}

const DeckContext = createContext<DeckState | null>(null)
/** A live deck's art comes through the app's image cache, as the cards in the builder do. */
const tiles = (decks: DeckSummary[]) => decks.map((d) => ({ ...d, art: d.art ? proxied(d.art) : null }))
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
  const [asking, setAsking] = useState<Asking>(null)
  const [decks, setDecks] = useState<DeckSummary[] | null>(null)
  const [decksError, setDecksError] = useState("")
  const id = useRef<string | null>(null)

  const loadDecks = useCallback(async () => {
    try {
      setDecks(tiles((await deckApi.list()).decks))
      setDecksError("")
    } catch (e) {
      // The app can't be reached (the hosted preview): the sample decks show instead.
      setDecks(null)
      setDecksError(e instanceof Error ? e.message : "")
    }
  }, [])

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
    const forget = () => {
      id.current = null
      remember(null)
      setPayload(null)
    }
    return {
      deck: payload ? toDeck(payload, true) : sample,
      live: !!payload,
      busy,
      error,
      clearError: () => setError(""),
      asking,
      ask: setAsking,
      decks: decks ?? sampleDecks,
      decksLive: decks !== null,
      decksError,
      loadDecks,
      renameDeck: async (deckId, name) => {
        if (deckId === id.current) {
          const ok = await run(() => deckApi.rename(deckId, name))
          await loadDecks()
          return ok
        }
        try {
          await deckApi.rename(deckId, name)
          await loadDecks()
          return true
        } catch (e) {
          setDecksError(e instanceof Error ? e.message : "Something went wrong.")
          return false
        }
      },
      // Deleting the open deck closes it: the Decks screen goes back to the sample.
      removeDeck: async (deckId) => {
        try {
          setDecks(tiles((await deckApi.remove(deckId)).decks))
          if (deckId === id.current) forget()
          return true
        } catch (e) {
          setDecksError(e instanceof Error ? e.message : "Something went wrong.")
          return false
        }
      },
      create: (form) => run(() => deckApi.create(form)),
      open: (deckId) => run(() => deckApi.open(deckId)),
      id: payload?.id ?? null,
      add: (name, qty, board) => change((i) => deckApi.add(i, name, qty, board)),
      move: (name, to) => change((i) => deckApi.move(i, name, to)),
      undo: () => change((i) => deckApi.undo(i)),
      redo: () => change((i) => deckApi.undo(i, true)),
      setPrinting: (name, printing) => change((i) => deckApi.printing(i, name, printing)),
      setQty: (name, qty) => change((i) => deckApi.qty(i, name, qty)),
      setTags: (name, tags) => change((i) => deckApi.tags(i, name, tags)),
      unpin: (pin) => change((i) => deckApi.unpin(i, pin)),
      rename: (name) => change((i) => deckApi.rename(i, name)),
      setCommanders: (names) => change((i) => deckApi.commander(i, names)),
      importList: (text) => change((i) => deckApi.importList(i, text)),
      settle: (line, name) => change((i) => deckApi.line(i, line, name)),
    }
  }, [payload, busy, error, asking, decks, decksError, loadDecks, run])

  return <DeckContext.Provider value={value}>{children}</DeckContext.Provider>
}

export function useDeck() {
  const value = useContext(DeckContext)
  if (!value) throw new Error("useDeck needs a DeckProvider above it")
  return value
}
