import { Check, ClipboardPaste, Layers, ListFilter, Pencil, Redo2, ScanSearch, Swords, Undo2, Upload } from "lucide-react"
import { useEffect, useState } from "react"

import type { Board } from "@/api/deck"
import { deckApi } from "@/api/deck"
import { Alert, AlertAction, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { InputGroup, InputGroupAddon, InputGroupInput } from "@/components/ui/input-group"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Textarea } from "@/components/ui/textarea"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { useAudit } from "@/screens/audit/audit-context"
import { usePlaytest } from "@/screens/playtest/use-playtest"

import { ArtDialog } from "./art-dialog"
import { CardPanel } from "./card-panel"
import { CardSearch } from "./card-search"
import { useDeck } from "./deck-context"
import { DeckGrid, DeckTable, type GroupBy } from "./deck-table"
import { NumbersPanel } from "./numbers-panel"
import { PinsPanel } from "./pins-panel"

type View = "text" | "compact" | "grid"

/** Paste more cards into the open deck, or give a deck a new name (here and in My Decks). */
export function TextDialog({ mode, start, onClose, onSave }: { mode: "paste" | "rename"; start: string; onClose: () => void; onSave: (text: string) => Promise<boolean> }) {
  const [text, setText] = useState(start)
  const [busy, setBusy] = useState(false)
  const paste = mode === "paste"
  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>{paste ? "Add a list of cards" : "Rename the deck"}</DialogTitle>
          <DialogDescription>{paste ? "One card per line, with a count in front if you want more than one. They are added to what is already here." : "The name shows in My Decks."}</DialogDescription>
        </DialogHeader>
        <form
          className="flex flex-col gap-4"
          onSubmit={(event) => {
            event.preventDefault()
            setBusy(true)
            void onSave(text).then((ok) => {
              setBusy(false)
              if (ok) onClose()
            })
          }}
        >
          {paste ? (
            <Textarea value={text} onChange={(e) => setText(e.target.value)} aria-label="Cards to add" placeholder={"1 Sol Ring\n1 Arcane Signet"} className="h-48 font-mono text-sm" />
          ) : (
            <Input value={text} onChange={(e) => setText(e.target.value)} aria-label="Deck name" className="h-10" autoComplete="off" />
          )}
          <DialogFooter>
            <Button type="button" variant="outline" onClick={onClose}>
              Cancel
            </Button>
            <Button type="submit" disabled={busy || !text.trim()}>
              {paste ? "Add the cards" : "Save the name"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}

/** The open deck, or the sample one until the player starts a deck. The player picks every card and writes every tag;
 *  each change goes to the app, which saves it and answers with the whole deck again. */
export function DeckBuilder() {
  const { deck, live, busy, error, clearError, ask, add, move, undo, redo, setQty, setTags, unpin, rename, setCommanders, importList, settle } = useDeck()
  const { ask: askAudit } = useAudit()
  const { test } = usePlaytest()
  const [view, setView] = useState<View>("text")
  const [groupBy, setGroupBy] = useState<GroupBy>("type")
  const [filter, setFilter] = useState("")
  const [picked, setPicked] = useState("")
  const [copied, setCopied] = useState(false)
  const [dialog, setDialog] = useState<"paste" | "rename" | "art" | null>(null)
  // Where a searched card goes: into the deck, or beside it in the Considering pile.
  const [board, setBoard] = useState<Board>("deck")

  // Every card on the page: the deck, then the pile beside it. Only the deck is counted, exported and audited.
  const cards = [...deck.cards, ...deck.considering]
  const card = cards.find((c) => c.name === picked) ?? cards[0]
  const list = { cards, groupBy, filter, selected: card?.name ?? "", onSelect: setPicked }

  // Cmd/Ctrl+Z takes back the last change to the deck, with Shift it comes back. Typing in a field keeps its own undo.
  const { can_undo: canUndo, can_redo: canRedo } = deck
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (!(e.metaKey || e.ctrlKey) || e.key.toLowerCase() !== "z" || !live || dialog) return
      const at = e.target as HTMLElement | null
      if (at && (at.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(at.tagName))) return
      e.preventDefault()
      if (e.shiftKey ? canRedo : canUndo) void (e.shiftKey ? redo() : undo())
    }
    window.addEventListener("keydown", onKey)
    return () => window.removeEventListener("keydown", onKey)
  }, [live, dialog, canUndo, canRedo, undo, redo])
  const leads = deck.commanders.map((c) => c.name)

  const toggleTag = (tag: string) => {
    if (!card) return
    void setTags(card.name, card.tags.includes(tag) ? card.tags.filter((t) => t !== tag) : [...card.tags, tag])
  }
  const lead = (on: boolean) => {
    if (!card) return
    // A second commander joins the first when the two can pair; otherwise it takes over.
    void setCommanders(on ? [card.name] : leads.filter((n) => n !== card.name))
  }
  const exportList = async () => {
    try {
      await navigator.clipboard.writeText(deck.decklist)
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
          <AlertDescription>Start your own to add cards, tag them your way and keep it. You can paste a list to begin with.</AlertDescription>
          <AlertAction>
            <Button onClick={() => ask("new")}>Start a deck</Button>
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
        <CardSearch
          className="w-full sm:w-72"
          find={deckApi.cards}
          disabled={!live}
          placeholder={board === "deck" ? "Add a card by name" : "Add a card to Considering"}
          onPick={(found) => {
            setPicked(found.name)
            void add(found.name, 1, board)
          }}
        />
        <ToggleGroup type="single" variant="outline" spacing={0} value={board} onValueChange={(v) => v && setBoard(v as Board)} aria-label="Where a new card goes" disabled={!live}>
          <ToggleGroupItem value="deck">Deck</ToggleGroupItem>
          <ToggleGroupItem value="maybe">Considering</ToggleGroupItem>
        </ToggleGroup>
        <Button variant="outline" disabled={!live} onClick={() => setDialog("paste")}>
          <ClipboardPaste />
          Add a list
        </Button>
        <div className="ml-auto flex flex-wrap items-center gap-2">
          <Button variant="outline" size="icon" className="size-10" aria-label="Undo" title="Undo" disabled={!live || busy || !deck.can_undo} onClick={() => void undo()}>
            <Undo2 />
          </Button>
          <Button variant="outline" size="icon" className="size-10" aria-label="Redo" title="Redo" disabled={!live || busy || !deck.can_redo} onClick={() => void redo()}>
            <Redo2 />
          </Button>
          <Button variant="outline" onClick={() => (window.location.hash = "decks")}>
            <Layers />
            My Decks
          </Button>
          <Button variant="outline" disabled={!live} onClick={() => setDialog("rename")}>
            <Pencil />
            Rename
          </Button>
          <Button variant="outline" disabled={!live} onClick={() => void exportList()}>
            {copied ? <Check /> : <Upload />}
            {copied ? "List copied" : "Export"}
          </Button>
        </div>
      </div>

      {live && (deck.notes.length > 0 || deck.unread.length > 0) && (
        <div className="rounded-xl border bg-card p-4">
          <p className="text-sm font-medium">Before it's a legal deck</p>
          <ul className="mt-2 flex flex-col gap-1.5">
            {deck.notes.map((note) => (
              <li key={note.key} className="flex gap-2 text-sm text-muted-foreground">
                <span className="mt-1.5 size-2 shrink-0 rounded-full bg-warn" />
                {note.text}
              </li>
            ))}
          </ul>
          {deck.unread.length > 0 && (
            <div className={deck.notes.length ? "mt-4 border-t pt-4" : "mt-2"}>
              <p className="text-sm text-muted-foreground">{deck.unread.length === 1 ? "One line of your list isn't a card I know:" : `${deck.unread.length} lines of your list aren't cards I know:`}</p>
              <ul className="mt-2 flex flex-col gap-2">
                {deck.unread.map((row) => (
                  <li key={row.line} className="flex flex-wrap items-center gap-2">
                    <span className="mr-2 font-mono text-sm">{row.line}</span>
                    {row.suggestions.map((name) => (
                      <Button key={name} variant="outline" disabled={busy} onClick={() => void settle(row.line, name)}>
                        It's {name}
                      </Button>
                    ))}
                    <Button variant="ghost" className="text-muted-foreground" disabled={busy} onClick={() => void settle(row.line)}>
                      Leave it out
                    </Button>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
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
            <SelectItem value="type">Card type</SelectItem>
            <SelectItem value="mv">Mana value</SelectItem>
            <SelectItem value="tag">My tags</SelectItem>
          </SelectContent>
        </Select>
        <div className="ml-auto flex flex-wrap items-center gap-2">
          <Button variant="outline" disabled={!deck.cards.length} onClick={() => test(deck.name, deck.cards)}>
            <Swords />
            Test Deck
          </Button>
          <Button disabled={!live || !deck.commanders.length} onClick={() => askAudit(true, deck.decklist)}>
            <ScanSearch />
            Audit this deck
          </Button>
        </div>
      </div>

      <div className="grid items-start gap-4 xl:grid-cols-[300px_minmax(0,1fr)_300px]">
        <div className="order-2 xl:sticky xl:top-34 xl:order-1 xl:max-h-[calc(100vh-10rem)] xl:overflow-y-auto xl:rounded-xl">
          {card ? (
            <CardPanel card={card} allTags={deck.tags} disabled={!live || busy} onQty={(qty) => void setQty(card.name, qty)} onToggleTag={toggleTag} onLead={lead} onMove={(intoDeck) => void move(card.name, intoDeck ? "deck" : "maybe")} onArt={() => setDialog("art")} />
          ) : (
            <div className="rounded-xl border border-dashed p-6 text-sm text-muted-foreground">Pick a card in the deck to see it here.</div>
          )}
        </div>
        <div className="order-1 min-w-0 xl:order-2">{view === "grid" ? <DeckGrid {...list} /> : <DeckTable {...list} compact={view === "compact"} />}</div>
        <div className="order-3 xl:sticky xl:top-34 xl:max-h-[calc(100vh-10rem)] xl:overflow-y-auto xl:rounded-xl">
          <PinsPanel pins={deck.pins ?? []} disabled={!live || busy} onRemove={(pin) => void unpin(pin)} />
          <NumbersPanel stats={deck.stats} />
        </div>
      </div>

      {dialog === "art" && card && <ArtDialog card={card} onClose={() => setDialog(null)} />}
      {dialog && dialog !== "art" && (
        <TextDialog mode={dialog} start={dialog === "rename" ? deck.name : ""} onClose={() => setDialog(null)} onSave={(text) => (dialog === "paste" ? importList(text) : rename(text))} />
      )}
    </div>
  )
}
