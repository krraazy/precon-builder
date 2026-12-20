import { cn } from "cn"
import { ArrowDownAZ, ChevronDown, Dices, Shuffle, Trash2 } from "lucide-react"
import { useState, type PointerEvent } from "react"

import { Button } from "@/components/ui/button"
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu"

import { CardTile } from "./card-tile"
import { useTable } from "./store"
import type { TableCard } from "./types"

const item = "h-10 gap-3 px-3"

/** The hand floats over the bottom of the battlefield. At rest it is tucked away: about half of each card shows
 *  above the window's edge. Moving the pointer onto it brings the whole hand up and makes it bigger; the card under
 *  the pointer grows again and its neighbours step aside. Only the cards take clicks: the battlefield around them
 *  stays live. A card is dragged out of the hand, or played with a double click. Every size follows --hand-w. */
export function Hand({ cards, selected, lifted, dragging, onSelect, onPoint, onGrab }: { cards: TableCard[]; selected: string | null; /** The card being dragged. */ lifted: string | null; /** Some card is being dragged: the hand shows where to drop it. */ dragging: boolean; onSelect: (card: TableCard) => void; onPoint: (id: string | null) => void; onGrab: (e: PointerEvent<HTMLElement>, card: TableCard) => void }) {
  const { move, moveAll, sortHand, discardRandom } = useTable()
  const [open, setOpen] = useState(false)
  const [over, setOver] = useState<number | null>(null)
  // The more cards, the tighter the overlap, so the hand never grows past about half of the room left of the piles.
  const overlap = cards.length > 1 ? `min(var(--hand-w) * -0.2, ((100vw - var(--piles-w) - 6rem) * 0.55 - var(--hand-w)) / ${cards.length - 1} - var(--hand-w))` : "0px"
  const slide = "transition-[translate,scale] duration-200 ease-out"
  const up = open || dragging
  return (
    <div className="pointer-events-none absolute inset-x-0 bottom-0 z-30 flex justify-center pr-(--piles-w)">
      {/* At rest the whole hand sits half a card (0.7 of its width) below the edge. */}
      <div className={cn("flex flex-col items-start gap-2", slide)} style={{ translate: up ? "0 0" : "0 calc(var(--hand-w) * 0.7)" }}>
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button
              variant="outline"
              className={cn("pointer-events-auto h-8 gap-1 bg-card/85 px-2 text-sm font-medium backdrop-blur-sm", slide)}
              // Stays clear of the cards as they grow.
              style={{ translate: open ? "0 calc(var(--hand-w) * -0.55)" : "0 0" }}
            >
              Hand
              <span className="font-normal text-muted-foreground tabular-nums">({cards.length})</span>
              <ChevronDown strokeWidth={1.5} className="text-muted-foreground" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="start" side="top" className="w-64 p-1.5">
            <DropdownMenuItem className={item} disabled={cards.length < 2} onSelect={sortHand}>
              <ArrowDownAZ strokeWidth={1.5} />
              Sort: lands first, then by name
            </DropdownMenuItem>
            <DropdownMenuItem className={item} disabled={!cards.length} onSelect={discardRandom}>
              <Dices strokeWidth={1.5} />
              Discard one at random
            </DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem className={item} disabled={!cards.length} onSelect={() => moveAll("hand", "graveyard")}>
              <Trash2 strokeWidth={1.5} />
              Discard the hand
            </DropdownMenuItem>
            <DropdownMenuItem className={item} disabled={!cards.length} onSelect={() => moveAll("hand", "library")}>
              <Shuffle strokeWidth={1.5} />
              Shuffle the hand into the library
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
        <div
          data-drop="hand"
          className={cn("pointer-events-auto flex origin-bottom rounded-t-lg", slide, open && !dragging && "scale-115", dragging && "min-h-[calc(var(--hand-w)*1.4)] min-w-[calc(var(--hand-w)*3)] outline outline-1 outline-input hover:outline-foreground")}
          onPointerEnter={() => setOpen(true)}
          onPointerLeave={() => {
            setOpen(false)
            setOver(null)
            onPoint(null)
          }}
        >
          {cards.map((c, i) => {
            const shift = dragging || over === null || over === i ? 0 : i < over ? -0.2 : 0.2
            const big = over === i && !dragging
            return (
              <div
                key={c.id}
                className={cn("origin-bottom", slide, big ? "z-50 scale-125" : "z-0")}
                style={{ marginLeft: i ? `calc(${overlap})` : 0, translate: `calc(var(--hand-w) * ${shift}) ${big ? "-4%" : "0"}` }}
                onPointerEnter={() => {
                  setOver(i)
                  onPoint(c.id)
                }}
                onPointerDown={(e) => onGrab(e, c)}
              >
                <CardTile card={c} size="hand" selected={selected === c.id} lifted={lifted === c.id} onClick={() => onSelect(c)} onDoubleClick={() => move(c.id, "battlefield")} />
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
