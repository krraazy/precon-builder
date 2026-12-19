import { Check, ListFilter, Plus, Save, Upload } from "lucide-react"
import { useEffect, useMemo, useState } from "react"

import { deckApi } from "@/api/deck"
import { Alert, AlertAction, AlertDescription, AlertTitle } from "@/components/ui/alert"

import { Button } from "@/components/ui/button"
import { InputGroup, InputGroupAddon, InputGroupInput } from "@/components/ui/input-group"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import type { DeckCard } from "@/mocks/deck"
import { deck as sampleDeck } from "@/mocks/deck"

import { CardPanel } from "./card-panel"
import { useDeck } from "./deck-context"
import { DeckGrid, DeckTable, type GroupBy } from "./deck-table"
import { price } from "./format"
import { NumbersPanel } from "./numbers-panel"
import { toSwap } from "./view"

type View = "text" | "compact" | "grid"

const TAGS = "one-shot-tags"
const storedTags = (id: string): Record<string, string[]> | null => {
  try {
    return JSON.parse(localStorage.getItem(`${TAGS}:${id}`) ?? "null")
  } catch {
    return null
  }
}

/** The open deck, or the sample one from src/mocks until a deck is built. Swaps go to the builder, which answers with
 *  the whole deck again. Tags are the player's own and stay in this browser. */
export function DeckBuilder() {
  const { deck, live, busy, error, clearError, ask, swap, undo, save } = useDeck()
  const [view, setView] = useState<View>("text")
  const [groupBy, setGroupBy] = useState<GroupBy>("job")
  const [filter, setFilter] = useState("")
  const [picked, setPicked] = useState("Soaring Thought-Thief")
  const [copied, setCopied] = useState(false)

  const total = deck.cards.reduce((n, c) => n + (c.qty ?? 1), 0) + 1
  const cost = deck.cards.reduce((n, c) => n + (c.price ?? 0) * (c.qty ?? 1), 0) + (deck.commander.price ?? 0)

  // The player's own tags. The builder only suggests a starting set for cards the player hasn't tagged yet.
  const deckId = deck.id ?? "sample"
  const [edits, setEdits] = useState<{ id: string; tags: Record<string, string[]> }>(() => ({ id: deckId, tags: storedTags(deckId) ?? {} }))
  const mine = useMemo(() => (edits.id === deckId ? edits.tags : (storedTags(deckId) ?? {})), [edits, deckId])
  const cards = useMemo(() => deck.cards.map((c) => ({ ...c, tags: mine[c.name] ?? c.tags ?? [] })), [deck, mine])
  const allTags = useMemo(() => [...new Set(cards.flatMap((c) => c.tags))].sort(), [cards])
  const toggleTag = (name: string, tag: string) => {
    const now = cards.find((c) => c.name === name)?.tags ?? []
    const tags = { ...mine, [name]: now.includes(tag) ? now.filter((t) => t !== tag) : [...now, tag] }
    setEdits({ id: deckId, tags })
    try {
      localStorage.setItem(`${TAGS}:${deckId}`, JSON.stringify(tags))
    } catch {
      // No storage here: the tags last for this visit.
    }
  }

  const selected = cards.some((c) => c.name === picked) ? picked : (cards.find((c) => c.job === "Theme") ?? cards[0]).name
  const card = cards.find((c) => c.name === selected) ?? cards[0]
  const list = { cards, groupBy, filter, selected, onSelect: setPicked }

  // What the picked card could be swapped for: the builder's own alternatives for a live deck.
  const [alts, setAlts] = useState<{ key: string; swaps: DeckCard[] } | null>(null)
  const altKey = `${deck.id}:${card.name}`
  useEffect(() => {
    if (!deck.id) return
    let on = true
    deckApi
      .alternatives(deck.id, card.name)
      .then((got) => on && setAlts({ key: altKey, swaps: got.alternatives.map((alt) => toSwap(alt, card.job)) }))
      .catch(() => on && setAlts({ key: altKey, swaps: [] }))
    return () => {
      on = false
    }
  }, [deck.id, card.name, card.job, altKey])
  const swaps = live ? (alts?.key === altKey ? alts.swaps : null) : (sampleDeck.swaps[card.job] ?? []).slice(0, 4)

  const exportList = async () => {
    try {
      await navigator.clipboard.writeText(deck.decklist ?? "")
      setCopied(true)
      window.setTimeout(() => setCopied(false), 2000)
    } catch {
      setCopied(false)
    }
  }

  return (
    <div className="flex flex-1 flex-col gap-4">
      {!live && (
        <Alert>
          <AlertTitle>This is a sample deck</AlertTitle>
          <AlertDescription>Build your own to swap cards and save it. Your tags work here too.</AlertDescription>
          <AlertAction>
            <Button onClick={() => ask(true)}>Build a deck</Button>
          </AlertAction>
        </Alert>
      )}
      {error && (
        <Alert className="border-transparent bg-fail-surface">
          <AlertTitle className="text-fail">That didn't work</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
          <AlertAction>
            <Button variant="ghost" onClick={clearError}>
              Dismiss
            </Button>
          </AlertAction>
        </Alert>
      )}
      <div className="flex flex-wrap items-center gap-2">
        <InputGroup className="w-full sm:w-64">
          <InputGroupAddon>
            <ListFilter />
          </InputGroupAddon>
          <InputGroupInput placeholder="Filter this deck" aria-label="Filter this deck" value={filter} onChange={(e) => setFilter(e.target.value)} />
        </InputGroup>
        <ToggleGroup type="single" variant="outline" spacing={0} value={view} onValueChange={(v) => v && setView(v as View)} aria-label="View">
          <ToggleGroupItem value="text">Text</ToggleGroupItem>
          <ToggleGroupItem value="compact">Compact</ToggleGroupItem>
          <ToggleGroupItem value="grid">Images</ToggleGroupItem>
        </ToggleGroup>
        <Select value={groupBy} onValueChange={(v) => setGroupBy(v as GroupBy)}>
          <SelectTrigger className="w-44" aria-label="Group by">
            <span className="text-muted-foreground">Group by</span>
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="job">Job</SelectItem>
            <SelectItem value="type">Card type</SelectItem>
            <SelectItem value="mv">Mana value</SelectItem>
            <SelectItem value="tag">My tags</SelectItem>
          </SelectContent>
        </Select>
        <div className="ml-auto flex items-center gap-2">
          <span className="mr-2 hidden text-sm text-muted-foreground lg:inline">
            {total} cards · Bracket {deck.bracket} · {price(cost)}
          </span>
          {live && (
            <Button variant="outline" onClick={() => ask(true)}>
              <Plus />
              New deck
            </Button>
          )}
          <Button variant="outline" disabled={!live} onClick={() => void exportList()}>
            {copied ? <Check /> : <Upload />}
            {copied ? "List copied" : "Export"}
          </Button>
          <Button disabled={!live || busy || !deck.unsaved} onClick={() => void save()}>
            <Save />
            {live && !deck.unsaved ? "Saved" : "Save deck"}
          </Button>
        </div>
      </div>

      <div className="grid items-start gap-4 xl:grid-cols-[300px_minmax(0,1fr)_300px]">
        <div className="order-2 xl:sticky xl:top-34 xl:order-1 xl:max-h-[calc(100vh-10rem)] xl:overflow-y-auto xl:rounded-xl">
          <CardPanel
            card={card}
            swaps={swaps}
            disabled={!live || busy}
            onSwap={(next) => void swap(card.name, next.name, next.source ?? "proven")}
            onUndo={card.canUndo ? () => void undo(card.name) : undefined}
            replaced={card.replaced ?? null}
            allTags={allTags}
            onToggleTag={(tag) => toggleTag(card.name, tag)}
          />
        </div>
        <div className="order-1 min-w-0 xl:order-2">
          {view === "grid" ? <DeckGrid {...list} /> : <DeckTable {...list} compact={view === "compact"} />}
        </div>
        <div className="order-3 xl:sticky xl:top-34 xl:max-h-[calc(100vh-10rem)] xl:overflow-y-auto xl:rounded-xl">
          <NumbersPanel comparison={deck.comparison} curve={deck.curve} />
        </div>
      </div>
    </div>
  )
}
