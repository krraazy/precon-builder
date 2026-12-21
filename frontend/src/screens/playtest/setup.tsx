import { cn } from "cn"
import { Crown, Dices, Plus, X } from "lucide-react"
import { useEffect, useRef, useState } from "react"

import { proxied } from "@/api/client"
import { deckApi, type DeckSummary } from "@/api/deck"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Select, SelectContent, SelectGroup, SelectItem, SelectLabel, SelectTrigger, SelectValue } from "@/components/ui/select"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { cardImage } from "@/lib/card-image"
import { sampleDeck } from "@/mocks/deck"
import { useAudit } from "@/screens/audit/audit-context"
import { toDeck } from "@/screens/deck-builder/view"

import { coverOf, deckOf, type ReadyDeck } from "./deal"
import { hasGame, useTable } from "./store"
import type { Rules } from "./types"

/** Player 1 and up to three opponents. */
const SEATS = 4

const MULLIGAN: Record<Rules["mulligan"], string> = {
  commander: "Each mulligan draws a new seven. The first one is free; after that, put one card on the bottom for every mulligan past the first.",
  london: "Each mulligan draws a new seven, then puts one card on the bottom for every mulligan taken.",
}

/** A seat on the new game screen: its deck once picked, and whether that deck is still loading or failed to. */
type Slot = { deck: ReadyDeck | null; loading?: boolean; failed?: boolean }

const sample = (): ReadyDeck => {
  const deck = toDeck(sampleDeck, false)
  return { key: "sample", name: deck.name, image: coverOf(deck.cards), cards: deck.cards }
}

/** The art of a card picture, for a seat's cover: Scryfall's art crop of the same card. */
function artOf(url: string) {
  const crop = (u: string) => u.replace("cards.scryfall.io/normal/", "cards.scryfall.io/art_crop/")
  if (url.startsWith("/img?u=")) return proxied(crop(decodeURIComponent(url.slice(7))))
  return crop(url)
}

/** The new game screen, after EDHPlay's solo game (the user's reference, 2026-12-21): Player 1 and up to three
 *  opponents, a deck for each, and every seat played by the player. A seat is clicked to pick its deck in the bar at
 *  the bottom; the rules for the game sit beside the seats. Test Deck and "Pick new decks" open it with their decks
 *  already in the seats. */
export function GameSetup({ onClose }: { onClose: () => void }) {
  const { game, settings, setup, set, closeSetup, begin } = useTable()
  const { audit, list } = useAudit()
  // The decks the screen opened with (Test Deck, or the seats of the game on the table) stay on offer.
  const [came] = useState<ReadyDeck[]>(() => setup ?? [])
  const [slots, setSlots] = useState<Slot[]>(() => (came.length ? came.slice(0, SEATS) : [null]).map((deck) => ({ deck })))
  const [picking, setPicking] = useState(0)
  const [decks, setDecks] = useState<DeckSummary[]>([])
  useEffect(() => {
    let live = true
    // The app can't be reached (the hosted preview): only the decks at hand and the sample are offered.
    deckApi.list().then(
      (r) => live && setDecks(r.decks),
      () => live && setDecks([]),
    )
    return () => {
      live = false
    }
  }, [])

  const audited: ReadyDeck | null = list ? { key: "audit", name: audit.deck, image: coverOf(list), cards: list } : null
  const [shown] = useState(sample)
  const known = [...came, ...(audited ? [audited] : []), shown]
  const playing = hasGame(game)
  const at = Math.min(picking, slots.length - 1)
  const ready = slots.every((s) => s.deck && !s.loading)

  /** Puts a seat's deck in; `only` leaves the seat alone unless it is still waiting for that deck. */
  const put = (seat: number, slot: Slot, only?: string) => setSlots((all) => all.map((s, i) => (i !== seat || (only !== undefined && s.deck?.key !== only) ? s : slot)))
  const pick = async (key: string, seat = at) => {
    const known1 = known.find((d) => d.key === key)
    if (known1) return put(seat, { deck: known1 })
    const saved = decks.find((d) => `deck:${d.id}` === key)
    if (!saved) return
    const cover = saved.image ? proxied(saved.image) : null
    put(seat, { deck: { key, name: saved.name, image: cover, cards: [] }, loading: true })
    try {
      const view = toDeck(await deckApi.open(saved.id), true)
      put(seat, { deck: { key, name: view.name, image: coverOf(view.cards) ?? cover, cards: view.cards } }, key)
    } catch {
      put(seat, { deck: null, failed: true }, key)
    }
  }
  const random = () => {
    const keys = decks.length ? decks.map((d) => `deck:${d.id}`) : known.map((d) => d.key)
    void pick(keys[Math.floor(Math.random() * keys.length)])
  }
  const add = () => {
    if (slots.length >= SEATS) return
    setSlots([...slots, { deck: null }])
    setPicking(slots.length)
  }
  const remove = (seat: number) => {
    setSlots(slots.filter((_, i) => i !== seat))
    setPicking(at >= seat ? Math.max(0, at - 1) : at)
  }

  return (
    <div className="playmat table-grid fixed inset-0 z-50 flex flex-col overflow-y-auto bg-background">
      <header className="sticky top-0 z-10 flex h-14 flex-none items-center gap-2 border-b bg-background/75 px-4 backdrop-blur-md">
        <h1 className="text-base font-semibold tracking-tight">New game</h1>
        <div className="ml-auto flex items-center gap-1.5">
          {playing && (
            <Button variant="outline" onClick={closeSetup}>
              Back to the game
            </Button>
          )}
          <Button
            variant="ghost"
            size="icon"
            aria-label="Close"
            onClick={() => {
              closeSetup()
              onClose()
            }}
          >
            <X strokeWidth={1.5} />
          </Button>
        </div>
      </header>

      <div className="flex flex-1 flex-col lg:flex-row">
        <aside aria-label="Game settings" className="flex flex-none flex-col gap-5 border-b bg-card/70 p-5 backdrop-blur-sm lg:w-80 lg:border-r lg:border-b-0">
          <h2 className="text-xs font-medium text-muted-foreground">Rules</h2>
          <div className="flex h-10 items-center justify-between rounded-lg border bg-background/60 px-3 text-sm">
            <span>Format</span>
            <span className="text-muted-foreground">Commander</span>
          </div>
          <div className="flex flex-col gap-2">
            <span className="text-sm">Starting life</span>
            <ToggleGroup type="single" variant="outline" spacing={0} className="w-full" value={String(settings.life)} onValueChange={(v) => v && set({ life: Number(v) })} aria-label="Starting life">
              {[20, 30, 40].map((n) => (
                <ToggleGroupItem key={n} value={String(n)} className="flex-1 tabular-nums">
                  {n}
                </ToggleGroupItem>
              ))}
            </ToggleGroup>
          </div>
          <div className="flex flex-col gap-2">
            <span className="text-sm">Mulligan</span>
            <ToggleGroup type="single" variant="outline" spacing={0} className="w-full" value={settings.mulligan} onValueChange={(v) => v && set({ mulligan: v as Rules["mulligan"] })} aria-label="Mulligan">
              <ToggleGroupItem value="commander" className="flex-1">
                Commander
              </ToggleGroupItem>
              <ToggleGroupItem value="london" className="flex-1">
                London
              </ToggleGroupItem>
            </ToggleGroup>
            <p className="text-xs leading-5 text-muted-foreground">{MULLIGAN[settings.mulligan]}</p>
          </div>
        </aside>

        <main className="flex flex-1 flex-col items-center justify-center gap-8 px-6 py-10">
          <div className="flex max-w-xl flex-col items-center gap-2 text-center">
            <h2 className="text-3xl font-semibold tracking-tight">Solo game</h2>
            <p className="text-sm text-balance text-muted-foreground">Add up to 3 opponents and pick a deck for each. You play every seat, and switch between them from the deck's name at the top of the table.</p>
          </div>
          <div className="grid w-full max-w-3xl grid-cols-1 gap-4 sm:grid-cols-2">
            {Array.from({ length: SEATS }, (_, i) => {
              const slot = slots[i]
              if (!slot)
                return (
                  <button
                    key={i}
                    type="button"
                    onClick={add}
                    className="flex aspect-16/10 flex-col items-center justify-center gap-3 rounded-xl border border-dashed border-input text-sm text-muted-foreground transition-colors outline-none hover:border-foreground/40 hover:text-foreground focus-visible:ring-3 focus-visible:ring-ring/50"
                  >
                    <span className="flex size-10 items-center justify-center rounded-lg border bg-card">
                      <Plus strokeWidth={1.5} />
                    </span>
                    Add opponent
                  </button>
                )
              const deck = slot.deck
              const chosen = i === at
              return (
                <div key={i} className={cn("relative aspect-16/10 overflow-hidden rounded-xl border bg-card transition-colors", chosen ? "border-foreground" : "hover:border-foreground/40")}>
                  {deck?.image && <img src={cardImage(artOf(deck.image))} alt="" draggable={false} className="absolute inset-0 size-full object-cover opacity-80" />}
                  <button type="button" aria-label={`Player ${i + 1}: pick a deck`} aria-pressed={chosen} onClick={() => setPicking(i)} className="absolute inset-0 flex flex-col justify-end text-left outline-none focus-visible:ring-3 focus-visible:ring-ring/50">
                    <span className="flex flex-col gap-0.5 border-t bg-background/85 px-4 py-3 backdrop-blur-sm">
                      <span className="flex items-center gap-2 text-base font-semibold">
                        {i === 0 && <Crown strokeWidth={1.5} className="size-4" aria-label="You start here" />}
                        Player {i + 1}
                      </span>
                      <span className={cn("truncate text-sm", deck && !slot.loading ? "text-foreground/80" : "text-muted-foreground")}>
                        {slot.loading ? `Loading ${deck?.name ?? "the deck"}…` : slot.failed ? "That deck couldn't be loaded. Pick another." : deck ? deck.name : "Pick a deck"}
                      </span>
                    </span>
                  </button>
                  {i > 0 && (
                    <Button variant="ghost" size="icon" aria-label={`Remove Player ${i + 1}`} className="absolute top-2 right-2 bg-background/70 backdrop-blur-sm" onClick={() => remove(i)}>
                      <X strokeWidth={1.5} />
                    </Button>
                  )}
                </div>
              )
            })}
          </div>
        </main>
      </div>

      <footer className="sticky bottom-0 z-10 flex h-16 flex-none items-center gap-3 border-t bg-background/75 px-4 backdrop-blur-md">
        <span className="hidden text-sm whitespace-nowrap text-muted-foreground md:inline">
          Deck for <span className="font-medium text-foreground">Player {at + 1}</span>
        </span>
        <Select value={slots[at]?.deck?.key ?? ""} onValueChange={(key) => void pick(key)}>
          <SelectTrigger className="w-full max-w-80 min-w-0" aria-label={`Deck for Player ${at + 1}`}>
            <SelectValue placeholder="Pick a deck" />
          </SelectTrigger>
          <SelectContent position="popper" side="top" className="max-h-96">
            {came.length > 0 && (
              <SelectGroup>
                <SelectLabel>Ready to play</SelectLabel>
                {came.map((d) => (
                  <SelectItem key={d.key} value={d.key}>
                    {d.name}
                  </SelectItem>
                ))}
              </SelectGroup>
            )}
            {decks.length > 0 && (
              <SelectGroup>
                <SelectLabel>My decks</SelectLabel>
                {decks.map((d) => (
                  <SelectItem key={d.id} value={`deck:${d.id}`}>
                    {/* One run of text, so the dot sits evenly between the two. Two decks can share a name: the
                        commander tells them apart. */}
                    <span className="truncate">
                      {d.name}
                      {d.commanders.length > 0 && <span className="text-muted-foreground"> · {d.commanders.join(" + ")}</span>}
                    </span>
                  </SelectItem>
                ))}
              </SelectGroup>
            )}
            {audited && (
              <SelectGroup>
                <SelectLabel>Deck audit</SelectLabel>
                <SelectItem value="audit">{audited.name}</SelectItem>
              </SelectGroup>
            )}
            <SelectGroup>
              <SelectLabel>Sample</SelectLabel>
              <SelectItem value="sample">{shown.name}</SelectItem>
            </SelectGroup>
          </SelectContent>
        </Select>
        <Button variant="outline" size="icon" aria-label="Pick a deck at random" onClick={random}>
          <Dices strokeWidth={1.5} />
        </Button>
        <Button className="ml-auto min-w-32" disabled={!ready} onClick={() => begin(slots.map((s) => s.deck!))}>
          Start game
        </Button>
      </footer>
    </div>
  )
}

/** After a reload, a saved game asks before it comes back: go on with it, or start a new one with the same decks
 *  already in their seats (the user's ask, 2026-12-21). Closing it any other way goes on with the game. */
export function ContinueGame() {
  const { game, resumed, resume, openSetup } = useTable()
  const go = useRef<HTMLButtonElement>(null)
  return (
    <Dialog open={!resumed} onOpenChange={(open) => !open && resume()}>
      <DialogContent
        showCloseButton={false}
        className="sm:max-w-md"
        onOpenAutoFocus={(e) => {
          e.preventDefault()
          go.current?.focus()
        }}
      >
        <DialogHeader>
          <DialogTitle>Continue your game?</DialogTitle>
          <DialogDescription>
            Your game was kept where you left it, on turn {game.turn}.
          </DialogDescription>
        </DialogHeader>
        <ul className="flex flex-col divide-y rounded-lg border text-sm">
          {game.seats.map((s) => (
            <li key={s.id} className="flex h-10 items-center gap-3 px-3">
              <span className="w-16 flex-none text-muted-foreground">{s.player === "You" ? "You" : s.player}</span>
              <span className="min-w-0 flex-1 truncate">{s.deck ?? s.commander}</span>
              <span className="text-muted-foreground tabular-nums">{s.life} life</span>
            </li>
          ))}
        </ul>
        <DialogFooter>
          <Button
            variant="outline"
            onClick={() => {
              resume()
              openSetup(game.seats.map(deckOf))
            }}
          >
            New game
          </Button>
          <Button ref={go} onClick={resume}>
            Continue
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
