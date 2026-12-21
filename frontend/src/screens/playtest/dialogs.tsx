import { ChevronDown, Minus, Plus } from "lucide-react"
import { useState } from "react"

import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu"
import { Input } from "@/components/ui/input"
import { Sheet, SheetContent, SheetDescription, SheetFooter, SheetHeader, SheetTitle } from "@/components/ui/sheet"
import { cardImage } from "@/lib/card-image"

import { useTable } from "./store"
import type { Seat, TableCard, ZoneName } from "./types"

const item = "h-10 px-3"

/** Which pile is open, and for the library whether it is a search or a look at the top cards. */
export type Viewing = { zone: "library" | "graveyard" | "exile"; top?: number; /** Count from the bottom of the library. */ bottom?: boolean }

const TITLE = { library: "Library", graveyard: "Graveyard", exile: "Exile" }

/** A pile laid out to look through. Clicking a card says where it goes. A library search lists the cards by name, so
 *  it gives nothing away about their order; a look at the top shows them in order, the top card first. */
export function PileDialog({ seat, viewing, onClose }: { seat: Seat; viewing: Viewing | null; onClose: () => void }) {
  const { move, shuffle, arrange } = useTable()
  const [q, setQ] = useState("")
  const [top, setTop] = useState(viewing?.top ?? 3)
  if (!viewing) return null
  const { zone } = viewing
  const looking = zone === "library" && viewing.top !== undefined
  const pile = viewing.bottom ? [...seat.zones[zone]] : [...seat.zones[zone]].reverse()
  const cards = looking ? pile.slice(0, top) : zone === "library" ? pile.sort((a, b) => a.name.localeCompare(b.name)) : pile
  const found = cards.filter((c) => c.name.toLowerCase().includes(q.trim().toLowerCase()))
  const ids = cards.map((c) => c.id)
  const send = (c: TableCard, to: ZoneName, pos?: "top" | "bottom") => move(c.id, to, { pos })
  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="flex max-h-[85svh] flex-col sm:max-w-4xl">
        <DialogHeader>
          <DialogTitle>{looking ? `${viewing.bottom ? "Bottom" : "Top"} of the library` : TITLE[zone]}</DialogTitle>
          <DialogDescription>
            {looking ? `The ${viewing.bottom ? "bottom" : "top"} card is first. Click a card to move it.` : `${seat.zones[zone].length} cards. Click a card to move it.`}
          </DialogDescription>
        </DialogHeader>
        {looking ? (
          <div className="flex items-center gap-2">
            <span className="text-sm text-muted-foreground">Cards to look at</span>
            <Button variant="outline" size="icon" aria-label="One fewer" disabled={top <= 1} onClick={() => setTop(top - 1)}>
              <Minus strokeWidth={1.5} />
            </Button>
            <span className="w-8 text-center font-medium tabular-nums">{Math.min(top, pile.length)}</span>
            <Button variant="outline" size="icon" aria-label="One more" disabled={top >= pile.length} onClick={() => setTop(top + 1)}>
              <Plus strokeWidth={1.5} />
            </Button>
          </div>
        ) : (
          <Input autoFocus value={q} onChange={(e) => setQ(e.target.value)} placeholder="Filter by name" aria-label="Filter by name" className="h-10" />
        )}
        <div className="-mx-1 grid min-h-40 flex-1 grid-cols-[repeat(auto-fill,minmax(7.5rem,1fr))] content-start gap-3 overflow-y-auto p-1">
          {found.map((c) => (
            <DropdownMenu key={c.id}>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" aria-label={c.name} className="relative aspect-5/7 h-auto w-full overflow-hidden rounded-md border bg-elevated p-0">
                  {c.image ? <img src={cardImage(c.image)} alt="" loading="lazy" className="size-full object-cover" /> : <span className="p-2 text-xs whitespace-normal">{c.name}</span>}
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent className="w-56 p-1.5">
                <DropdownMenuItem className={item} onSelect={() => send(c, "hand")}>
                  To hand
                </DropdownMenuItem>
                <DropdownMenuItem className={item} onSelect={() => send(c, "battlefield")}>
                  To the battlefield
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuItem className={item} onSelect={() => send(c, "library", "top")}>
                  Top of the library
                </DropdownMenuItem>
                <DropdownMenuItem className={item} onSelect={() => send(c, "library", "bottom")}>
                  Bottom of the library
                </DropdownMenuItem>
                {zone !== "graveyard" && (
                  <DropdownMenuItem className={item} onSelect={() => send(c, "graveyard")}>
                    To the graveyard
                  </DropdownMenuItem>
                )}
                {zone !== "exile" && (
                  <DropdownMenuItem className={item} onSelect={() => send(c, "exile")}>
                    To exile
                  </DropdownMenuItem>
                )}
              </DropdownMenuContent>
            </DropdownMenu>
          ))}
          {!found.length && <p className="col-span-full py-8 text-center text-sm text-muted-foreground">{cards.length ? "No card by that name." : "Nothing here."}</p>}
        </div>
        <DialogFooter>
          {zone === "library" && !looking && (
            <Button
              variant="outline"
              onClick={() => {
                shuffle()
                onClose()
              }}
            >
              Shuffle and close
            </Button>
          )}
          {looking && (
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="outline" disabled={!cards.length}>
                  All of these
                  <ChevronDown strokeWidth={1.5} className="text-muted-foreground" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-64 p-1.5">
                <DropdownMenuItem className={item} onSelect={() => arrange(ids, "top")}>
                  Back on top in a random order
                </DropdownMenuItem>
                <DropdownMenuItem className={item} onSelect={() => arrange(ids, "bottom")}>
                  On the bottom in a random order
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                {(["battlefield", "hand", "graveyard", "exile"] as const).map((to) => (
                  <DropdownMenuItem key={to} className={item} onSelect={() => move(ids, to)}>
                    {{ battlefield: "To the battlefield", hand: "To hand", graveyard: "To the graveyard", exile: "To exile" }[to]}
                  </DropdownMenuItem>
                ))}
              </DropdownMenuContent>
            </DropdownMenu>
          )}
          <Button onClick={onClose}>Done</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

/** Asks for a number of cards, for drawing, milling or looking at several. */
export function AmountDialog({ title, ask, most, onPick, onClose }: { title: string; ask: string; most: number; onPick: (n: number) => void; onClose: () => void }) {
  const [n, setN] = useState("3")
  const amount = Math.min(most, Math.max(0, Math.floor(Number(n)) || 0))
  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="sm:max-w-sm">
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
          <DialogDescription>{ask}</DialogDescription>
        </DialogHeader>
        <form
          className="flex gap-2"
          onSubmit={(e) => {
            e.preventDefault()
            if (!amount) return
            onClose()
            onPick(amount)
          }}
        >
          <Input autoFocus inputMode="numeric" value={n} onChange={(e) => setN(e.target.value.replace(/\D/g, ""))} onFocus={(e) => e.target.select()} aria-label="How many" className="h-10 tabular-nums" />
          <Button type="submit" disabled={!amount}>
            {amount > 1 ? `${amount} cards` : "1 card"}
          </Button>
        </form>
      </DialogContent>
    </Dialog>
  )
}

const COMMON: [string, string][] = [
  ["Treasure", ""],
  ["Food", ""],
  ["Clue", ""],
  ["Soldier", "1/1"],
  ["Spirit", "1/1"],
  ["Zombie", "2/2"],
  ["Beast", "3/3"],
  ["Dragon", "5/5"],
]

/** Make a token: one of the usual ones, or any name with a power and toughness. */
export function TokenDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const token = useTable((s) => s.token)
  const [name, setName] = useState("")
  const [stats, setStats] = useState("")
  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Tokens</DialogTitle>
          <DialogDescription>Each click puts one on the battlefield. To copy a card, right-click it.</DialogDescription>
        </DialogHeader>
        <div className="grid grid-cols-2 gap-2">
          {COMMON.map(([n, s]) => (
            <Button key={n} variant="outline" className="justify-between" onClick={() => token(n, s)}>
              {n}
              <span className="text-muted-foreground tabular-nums">{s}</span>
            </Button>
          ))}
        </div>
        <form
          className="flex gap-2"
          onSubmit={(e) => {
            e.preventDefault()
            if (name.trim()) token(name.trim(), stats.trim())
          }}
        >
          <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="Any name" aria-label="Token name" className="h-10" />
          <Input value={stats} onChange={(e) => setStats(e.target.value)} placeholder="2/2" aria-label="Power and toughness" className="h-10 w-20" />
          <Button type="submit" disabled={!name.trim()}>
            Make
          </Button>
        </form>
      </DialogContent>
    </Dialog>
  )
}

/** Start the game over: asked first, since it clears the table. */
export function RestartDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const restart = useTable((s) => s.restart)
  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Start a new game?</DialogTitle>
          <DialogDescription>Every deck is shuffled and draws seven. Undo brings this game back.</DialogDescription>
        </DialogHeader>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            Keep playing
          </Button>
          <Button
            onClick={() => {
              restart()
              onClose()
            }}
          >
            Restart
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

/** Everything that happened, turn by turn, oldest first. */
export function LogSheet({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { game, clearLog } = useTable()
  const [copied, setCopied] = useState(false)
  const many = game.seats.length > 1
  const who = (id: string) => game.seats.find((s) => s.id === id)?.commander ?? "A deck"
  const turns = [...new Set(game.log.map((e) => e.turn))]
  const text = turns.map((t) => [`Turn ${t}`, ...game.log.filter((e) => e.turn === t).map((e) => `  ${many ? `${who(e.seat)}: ` : ""}${e.text}`)].join("\n")).join("\n\n")
  return (
    <Sheet open={open} onOpenChange={(o) => !o && onClose()}>
      <SheetContent className="flex w-full flex-col gap-0 sm:max-w-md">
        <SheetHeader>
          <SheetTitle>Game log</SheetTitle>
          <SheetDescription>{game.log.length ? `${game.log.length} moves so far.` : "Nothing has happened yet."}</SheetDescription>
        </SheetHeader>
        <div className="flex-1 space-y-5 overflow-y-auto px-4 pb-4">
          {turns.map((t) => (
            <section key={t}>
              <h3 className="mb-1.5 text-xs font-medium text-muted-foreground">Turn {t}</h3>
              <ol className="space-y-1.5 text-sm">
                {game.log
                  .filter((e) => e.turn === t)
                  .map((e) => (
                    <li key={e.id}>
                      {many && <span className="text-muted-foreground">{who(e.seat)}: </span>}
                      {e.text}
                    </li>
                  ))}
              </ol>
            </section>
          ))}
        </div>
        <SheetFooter className="flex-row border-t">
          <Button variant="outline" className="flex-1" disabled={!game.log.length} onClick={clearLog}>
            Clear
          </Button>
          <Button
            className="flex-1"
            disabled={!game.log.length}
            onClick={() => {
              void navigator.clipboard.writeText(text).then(() => {
                setCopied(true)
                window.setTimeout(() => setCopied(false), 1500)
              })
            }}
          >
            {copied ? "Copied" : "Copy the log"}
          </Button>
        </SheetFooter>
      </SheetContent>
    </Sheet>
  )
}
