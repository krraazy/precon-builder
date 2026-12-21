import { Download, Layers, MoreHorizontal, Pencil, Plus, Search, SquareArrowOutUpRight, Trash2 } from "lucide-react"
import { useEffect, useState } from "react"

import type { DeckSummary } from "@/api/deck"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu"
import { InputGroup, InputGroupAddon, InputGroupInput } from "@/components/ui/input-group"
import { artCredit } from "@/lib/card-image"
import { cn } from "@/lib/utils"
import { TextDialog } from "@/screens/deck-builder/deck-builder"
import { useDeck } from "@/screens/deck-builder/deck-context"

const item = "h-10 gap-3 px-3"
const day = (seconds: number) =>
  new Date(seconds * 1000).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
  })

/** One deck: the commander's art behind its name, the commander, its colors and how many cards it has. */
function DeckTile({ deck, off, onOpen, onRename, onDelete }: { deck: DeckSummary; off: boolean; onOpen: () => void; onRename: () => void; onDelete: () => void }) {
  const lead = deck.commanders.join(" and ")
  return (
    // Art is dark more often than not, so a tile with art keeps the dark colors in light mode too (the `dark` class
    // scopes the dark tokens to the tile): light words on a dark veil read on any art.
    <div className={cn("group/tile relative aspect-[5/3] overflow-hidden rounded-xl border bg-card text-foreground", deck.art && "dark")}>
      {deck.art ? (
        <>
          <img src={deck.art} alt="" loading="lazy" className="absolute inset-0 size-full object-cover" />
          {/* A flat veil keeps the name readable on any art; it lifts a little under the pointer. */}
          <div className="absolute inset-0 bg-background/60 transition-colors duration-150 ease-out group-hover/tile:bg-background/40" />
        </>
      ) : (
        <div className="absolute inset-0 flex items-center justify-center text-muted-foreground transition-colors duration-150 ease-out group-hover/tile:bg-elevated">
          <Layers className="size-5" />
        </div>
      )}
      <Button
        variant="ghost"
        aria-label={`Open ${deck.name}`}
        className="absolute inset-0 size-full rounded-xl p-0 hover:bg-transparent disabled:opacity-100 dark:hover:bg-transparent"
        disabled={off}
        onClick={onOpen}
      />
      <div className="pointer-events-none relative flex h-full flex-col justify-between p-4">
        <div className="min-w-0">
          <p className="line-clamp-2 text-base font-semibold tracking-tight">{deck.name}</p>
          <p className="mt-0.5 truncate text-sm text-foreground/75">{lead && lead !== deck.name ? lead : lead ? "Commander" : "No commander yet"}</p>
        </div>
        <div className="flex items-end justify-between gap-2">
          <div className="flex min-w-0 flex-col gap-1.5">
            <div className="flex min-w-0 items-center gap-2">
              {deck.colors && (
                <span className="flex gap-1" aria-label={`Colors ${deck.colors}`}>
                  {[...deck.colors].map((c) => (
                    <span key={c} className="flex size-5 items-center justify-center rounded-sm border border-foreground/20 bg-background/70 text-xs font-medium">
                      {c}
                    </span>
                  ))}
                </span>
              )}
              <span className="truncate text-xs text-foreground/75">
                {deck.cards} {deck.cards === 1 ? "card" : "cards"} · {day(deck.updated)}
              </span>
            </div>
            {/* Scryfall's rule for an art crop: the artist and the copyright beside it. */}
            {deck.art && <span className="truncate text-xs text-foreground/60">{artCredit(deck.artist)}</span>}
          </div>
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button
                variant="ghost"
                size="icon"
                aria-label={`More for ${deck.name}`}
                disabled={off}
                className="pointer-events-auto -mr-2 -mb-2 text-foreground/75 hover:bg-background/70 dark:hover:bg-background/70"
              >
                <MoreHorizontal />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-48 p-1.5">
              <DropdownMenuItem className={item} onSelect={onOpen}>
                <SquareArrowOutUpRight />
                Open
              </DropdownMenuItem>
              <DropdownMenuItem className={item} onSelect={onRename}>
                <Pencil />
                Rename
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem className={item} variant="destructive" onSelect={onDelete}>
                <Trash2 />
                Delete
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </div>
    </div>
  )
}

/** Are you sure? Deleting a deck can't be taken back. */
function DeleteDialog({ deck, onClose, onDelete }: { deck: DeckSummary; onClose: () => void; onDelete: () => Promise<boolean> }) {
  const [busy, setBusy] = useState(false)
  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Delete {deck.name}?</DialogTitle>
          <DialogDescription>The deck and your tags on its cards are gone for good. Your other decks stay as they are.</DialogDescription>
        </DialogHeader>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            Keep it
          </Button>
          <Button
            variant="outline"
            className="text-fail"
            disabled={busy}
            onClick={() => {
              setBusy(true)
              void onDelete().then(() => onClose())
            }}
          >
            Delete the deck
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

/** Every deck the player has, each its own entry: open one, rename it, delete it, start or import another. Until the
 *  app answers (the hosted preview), the sample decks show and nothing on them can be changed. */
export function MyDecks() {
  const { decks, decksLive, decksError, loadDecks, renameDeck, removeDeck, open, ask, busy, error } = useDeck()
  const [byCommander, setByCommander] = useState("")
  const [byName, setByName] = useState("")
  const [renaming, setRenaming] = useState<DeckSummary | null>(null)
  const [doomed, setDoomed] = useState<DeckSummary | null>(null)
  const [loaded, setLoaded] = useState(false)

  // Read the list each time My Decks opens: a deck changed or started elsewhere shows as it is now.
  useEffect(() => {
    void loadDecks().then(() => setLoaded(true))
  }, [loadDecks])

  const has = (text: string, part: string) => text.toLowerCase().includes(part.trim().toLowerCase())
  const shown = decks.filter((d) => has(d.commanders.join(" "), byCommander) && has(d.name, byName))
  const filtered = !!(byCommander.trim() || byName.trim())
  const go = (id: string) => void open(id).then((ok) => ok && (window.location.hash = "deck"))
  const problem = decksLive ? decksError || error : ""

  return (
    <div className="flex flex-1 flex-col gap-4">
      {loaded && !decksLive && (
        <Alert>
          <AlertTitle>These are sample decks</AlertTitle>
          <AlertDescription>The One Shot app isn't answering, so your own decks can't be shown. Start it with python3 app.py.</AlertDescription>
        </Alert>
      )}
      {problem && (
        <Alert className="border-transparent bg-fail-surface">
          <AlertTitle className="text-fail">That didn't work</AlertTitle>
          <AlertDescription>{problem}</AlertDescription>
        </Alert>
      )}
      <div className="flex flex-wrap items-center gap-2">
        <InputGroup className="w-full sm:w-64">
          <InputGroupAddon>
            <Search />
          </InputGroupAddon>
          <InputGroupInput placeholder="Search by commander" aria-label="Search by commander" value={byCommander} onChange={(e) => setByCommander(e.target.value)} />
        </InputGroup>
        <InputGroup className="w-full sm:w-64">
          <InputGroupAddon>
            <Search />
          </InputGroupAddon>
          <InputGroupInput placeholder="Search by deck name" aria-label="Search by deck name" value={byName} onChange={(e) => setByName(e.target.value)} />
        </InputGroup>
        {decks.length > 0 && (
          <p className="px-1 text-sm text-muted-foreground">{filtered ? `${shown.length} of ${decks.length} decks` : `${decks.length} ${decks.length === 1 ? "deck" : "decks"}`}</p>
        )}
        <Button className="ml-auto" onClick={() => ask("new")}>
          <Plus />
          New deck
        </Button>
      </div>
      {shown.length > 0 ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-4">
          {shown.map((deck) => (
            <DeckTile key={deck.id} deck={deck} off={!decksLive || busy} onOpen={() => go(deck.id)} onRename={() => setRenaming(deck)} onDelete={() => setDoomed(deck)} />
          ))}
        </div>
      ) : decks.length > 0 ? (
        <div className="flex flex-1 flex-col items-center justify-center gap-2 rounded-xl border border-dashed p-10 text-center">
          <p className="text-sm text-muted-foreground">No deck matches that search.</p>
        </div>
      ) : (
        <div className="flex flex-1 flex-col items-center justify-center gap-2 rounded-xl border border-dashed p-10 text-center">
          <p className="text-2xl font-semibold tracking-tight">No decks yet</p>
          <p className="max-w-md text-sm text-muted-foreground">
            Start one around a commander, or import a list from Moxfield, Archidekt or any other site. Each deck you make or import is kept here.
          </p>
          <div className="mt-4 flex gap-2">
            <Button variant="outline" onClick={() => ask("import")}>
              <Download />
              Import a deck
            </Button>
            <Button onClick={() => ask("new")}>
              <Plus />
              New deck
            </Button>
          </div>
        </div>
      )}
      {renaming && <TextDialog mode="rename" start={renaming.name} onClose={() => setRenaming(null)} onSave={(name) => renameDeck(renaming.id, name)} />}
      {doomed && <DeleteDialog deck={doomed} onClose={() => setDoomed(null)} onDelete={() => removeDeck(doomed.id)} />}
    </div>
  )
}
