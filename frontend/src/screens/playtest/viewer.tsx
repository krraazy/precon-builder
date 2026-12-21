import { ChevronDown, EllipsisVertical, Minus, Plus } from "lucide-react"
import { useState } from "react"

import { Button } from "@/components/ui/button"
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu"
import { Input } from "@/components/ui/input"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Sheet, SheetContent, SheetDescription, SheetFooter, SheetHeader, SheetTitle } from "@/components/ui/sheet"
import { cardImage } from "@/lib/card-image"

import { useTable } from "./store"
import type { Seat, TableCard, ZoneName } from "./types"

const item = "h-10 px-3"

/** Which pile is open in the side panel: all of it, some cards from the top or the bottom of the library, or one
 *  card picked out. */
export type Viewing = { zone: "library" | "graveyard" | "exile" | "hand"; top?: number; /** Count from the bottom of the library. */ bottom?: boolean; /** Only this card (picked at random). */ only?: string }

const TITLE = { library: "Library", graveyard: "Graveyard", exile: "Exile", hand: "Hand" }
const TYPES = ["Creature", "Land", "Instant", "Sorcery", "Artifact", "Enchantment", "Planeswalker", "Battle"]
const VALUES = ["0", "1", "2", "3", "4", "5", "6", "7+"]

/** A pile laid out to look through, in a panel on the right so the table stays in view and in use: the card under
 *  the pointer large on top, filters, then the names in the pile's own order (the top card first), each with a menu
 *  that says where it goes. Every way of viewing a pile opens this panel. */
export function PilePanel({ seat, viewing, onClose }: { seat: Seat; viewing: Viewing; onClose: () => void }) {
  const { move, shuffle, arrange } = useTable()
  const [q, setQ] = useState("")
  const [type, setType] = useState("all")
  const [value, setValue] = useState("all")
  const [top, setTop] = useState(viewing.top ?? 3)
  const [shown, setShown] = useState<string | null>(null)
  const { zone } = viewing
  const some = zone === "library" && viewing.top !== undefined
  const pile = viewing.bottom || zone === "hand" ? [...seat.zones[zone]] : [...seat.zones[zone]].reverse()
  const cards = viewing.only ? pile.filter((c) => c.id === viewing.only) : some ? pile.slice(0, top) : pile
  const found = cards.filter(
    (c) =>
      c.name.toLowerCase().includes(q.trim().toLowerCase()) &&
      (type === "all" || new RegExp(`\\b${type}\\b`).test(c.typeLine.split("//")[0])) &&
      (value === "all" || (c.mv !== undefined && (value === "7+" ? c.mv >= 7 : c.mv === Number(value)))),
  )
  const ids = cards.map((c) => c.id)
  const big = found.find((c) => c.id === shown) ?? found[0]
  const send = (c: TableCard, to: ZoneName, pos?: "top" | "bottom") => move(c.id, to, { pos })
  const title = viewing.only ? `Random card of ${TITLE[zone]}` : some ? `${viewing.bottom ? "Bottom" : "Top"} ${cards.length === 1 ? "card" : `${cards.length} cards`} of Library` : `All cards of ${TITLE[zone]} (${cards.length})`
  return (
    <Sheet open modal={false} onOpenChange={(open) => !open && onClose()}>
      <SheetContent className="gap-0 p-0" onInteractOutside={(e) => e.preventDefault()}>
        <SheetHeader className="p-4 pb-2">
          <SheetTitle>{title}</SheetTitle>
          <SheetDescription className="sr-only">{zone === "library" ? "The top card is first." : "The newest card is first."} Open a card's menu to move it.</SheetDescription>
        </SheetHeader>
        <div className="flex flex-col gap-2 px-4 pb-2">
          <div className="mx-auto aspect-5/7 w-3/5 overflow-hidden rounded-lg border bg-elevated">
            {big?.image ? <img src={cardImage(big.image)} alt={big.name} className="size-full object-cover" /> : big ? <span className="flex size-full items-center justify-center p-3 text-center text-sm">{big.name}</span> : null}
          </div>
          {some && !viewing.only && (
            <div className="flex items-center gap-2">
              <span className="flex-1 text-sm text-muted-foreground">Cards to look at</span>
              <Button variant="outline" size="icon" aria-label="One fewer" disabled={top <= 1} onClick={() => setTop(top - 1)}>
                <Minus strokeWidth={1.5} />
              </Button>
              <span className="w-8 text-center font-medium tabular-nums">{Math.min(top, pile.length)}</span>
              <Button variant="outline" size="icon" aria-label="One more" disabled={top >= pile.length} onClick={() => setTop(top + 1)}>
                <Plus strokeWidth={1.5} />
              </Button>
            </div>
          )}
          <div className="flex gap-2">
            <Select value={type} onValueChange={setType}>
              <SelectTrigger aria-label="Filter by type" className="h-10! flex-1">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">Filter by type</SelectItem>
                {TYPES.map((t) => (
                  <SelectItem key={t} value={t}>
                    {t}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Select value={value} onValueChange={setValue}>
              <SelectTrigger aria-label="Filter by mana value" className="h-10! w-24">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">CMC</SelectItem>
                {VALUES.map((v) => (
                  <SelectItem key={v} value={v}>
                    {v}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Filter" aria-label="Filter by name" className="h-10" />
        </div>
        <div className="min-h-0 flex-1 overflow-y-auto border-t px-2 py-1" onPointerLeave={() => setShown(null)}>
          {found.map((c) => (
            <div key={c.id} data-row={c.name} className="flex items-center rounded-md hover:bg-elevated" onPointerEnter={() => setShown(c.id)}>
              <Button variant="ghost" className="h-10 min-w-0 flex-1 justify-start px-3 font-normal hover:bg-transparent" onFocus={() => setShown(c.id)} onDoubleClick={() => zone !== "hand" && send(c, "hand")}>
                <span className="truncate">{c.name}</span>
                {c.faceDown && <span className="text-muted-foreground">face down</span>}
              </Button>
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button variant="ghost" size="icon" aria-label={`Move ${c.name}`}>
                    <EllipsisVertical strokeWidth={1.5} />
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end" className="w-56 p-1.5">
                  {zone !== "hand" && (
                    <DropdownMenuItem className={item} onSelect={() => send(c, "hand")}>
                      To hand
                    </DropdownMenuItem>
                  )}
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
            </div>
          ))}
          {!found.length && <p className="py-8 text-center text-sm text-muted-foreground">{cards.length ? "No card matches." : "Nothing here."}</p>}
        </div>
        <SheetFooter className="flex-row gap-2 border-t p-3">
          {some && !viewing.only && (
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="outline" className="flex-1" disabled={!cards.length}>
                  All of these
                  <ChevronDown strokeWidth={1.5} className="text-muted-foreground" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="start" className="w-64 p-1.5">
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
          <Button variant="outline" className="flex-1" onClick={onClose}>
            Close
          </Button>
          {zone === "library" && (
            <Button
              className="flex-1"
              onClick={() => {
                shuffle()
                onClose()
              }}
            >
              Close and Shuffle
            </Button>
          )}
        </SheetFooter>
      </SheetContent>
    </Sheet>
  )
}
