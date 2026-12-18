import { ListFilter, Save, Upload } from "lucide-react"
import { useMemo, useState } from "react"

import { Button } from "@/components/ui/button"
import { InputGroup, InputGroupAddon, InputGroupInput } from "@/components/ui/input-group"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { deck } from "@/mocks/deck"

import { CardPanel } from "./card-panel"
import { DeckGrid, DeckTable, type GroupBy } from "./deck-table"
import { price } from "./format"
import { NumbersPanel } from "./numbers-panel"

type View = "text" | "compact" | "grid"

const total = deck.cards.reduce((n, c) => n + (c.qty ?? 1), 0) + 1
const cost = deck.cards.reduce((n, c) => n + (c.price ?? 0) * (c.qty ?? 1), 0) + (deck.commander.price ?? 0)

/** Phase 3, static: a real exported deck from src/mocks, no API calls. Picking a row only changes the left panel. */
export function DeckBuilder() {
  const [view, setView] = useState<View>("text")
  const [groupBy, setGroupBy] = useState<GroupBy>("job")
  const [filter, setFilter] = useState("")
  const [selected, setSelected] = useState("Soaring Thought-Thief")

  // The player's own tags, starting from the builder's suggestions. Kept on this screen only until it is wired up.
  const [tags, setTags] = useState<Record<string, string[]>>(() =>
    Object.fromEntries(deck.cards.map((c) => [c.name, c.tags ?? []])),
  )
  const cards = useMemo(() => deck.cards.map((c) => ({ ...c, tags: tags[c.name] ?? [] })), [tags])
  const allTags = useMemo(() => [...new Set(Object.values(tags).flat())].sort(), [tags])
  const toggleTag = (name: string, tag: string) =>
    setTags((all) => {
      const mine = all[name] ?? []
      return { ...all, [name]: mine.includes(tag) ? mine.filter((t) => t !== tag) : [...mine, tag] }
    })

  const card = cards.find((c) => c.name === selected) ?? cards[0]
  const list = { cards, groupBy, filter, selected, onSelect: setSelected }

  return (
    <div className="flex flex-1 flex-col gap-4">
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
          <Button variant="outline">
            <Upload />
            Export
          </Button>
          <Button>
            <Save />
            Save deck
          </Button>
        </div>
      </div>

      <div className="grid items-start gap-4 xl:grid-cols-[300px_minmax(0,1fr)_300px]">
        <div className="order-2 xl:sticky xl:top-34 xl:order-1 xl:max-h-[calc(100vh-10rem)] xl:overflow-y-auto xl:rounded-xl">
          <CardPanel
            card={card}
            swaps={(deck.swaps[card.job] ?? []).slice(0, 4)}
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
