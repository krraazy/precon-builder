import { cn } from "cn"
import { ChevronDown } from "lucide-react"
import { useState } from "react"

import { Button } from "@/components/ui/button"

import { CardTile } from "./card-tile"
import type { TableCard } from "./types"

/** The hand floats over the bottom of the battlefield. At rest it is tucked away: about half of each card shows
 *  above the window's edge. Moving the pointer onto it brings the whole hand up and makes it bigger; the card under
 *  the pointer grows again and its neighbours step aside. Only the cards take clicks: the battlefield around them
 *  stays live. Every size follows --hand-w, so it scales with the window. */
export function Hand({ cards, selected, onSelect, onPoint }: { cards: TableCard[]; selected: string | null; onSelect: (card: TableCard) => void; onPoint: (id: string | null) => void }) {
  const [open, setOpen] = useState(false)
  const [over, setOver] = useState<number | null>(null)
  // The more cards, the tighter the overlap, so the hand never grows past about half of the room left of the piles.
  const overlap = cards.length > 1 ? `min(var(--hand-w) * -0.2, (100vw - var(--piles-w) - 6rem) * 0.55 - var(--hand-w) / ${cards.length - 1} - var(--hand-w))` : "0px"
  const move = "transition-[translate,scale] duration-200 ease-out"
  return (
    <div className="pointer-events-none absolute inset-x-0 bottom-0 z-30 flex justify-center pr-(--piles-w)">
      {/* At rest the whole hand sits half a card (0.7 of its width) below the edge. */}
      <div className={cn("flex flex-col items-start gap-2", move)} style={{ translate: open ? "0 0" : "0 calc(var(--hand-w) * 0.7)" }}>
        <Button
          variant="outline"
          className={cn("pointer-events-auto h-8 gap-1 bg-card/85 px-2 text-sm font-medium backdrop-blur-sm", move)}
          // Stays clear of the cards as they grow.
          style={{ translate: open ? "0 calc(var(--hand-w) * -0.55)" : "0 0" }}
        >
          Hand
          <span className="font-normal text-muted-foreground tabular-nums">({cards.length})</span>
          <ChevronDown strokeWidth={1.5} className="text-muted-foreground" />
        </Button>
        <div
          className={cn("pointer-events-auto flex origin-bottom", move, open && "scale-115")}
          onPointerEnter={() => setOpen(true)}
          onPointerLeave={() => {
            setOpen(false)
            setOver(null)
            onPoint(null)
          }}
        >
          {cards.map((c, i) => {
            const shift = over === null || over === i ? 0 : i < over ? -0.2 : 0.2
            return (
              <div
                key={c.id}
                className={cn("origin-bottom", move, over === i ? "z-50 scale-125" : "z-0")}
                style={{ marginLeft: i ? `calc(${overlap})` : 0, translate: `calc(var(--hand-w) * ${shift}) ${over === i ? "-4%" : "0"}` }}
                onPointerEnter={() => {
                  setOver(i)
                  onPoint(c.id)
                }}
              >
                <CardTile card={c} size="hand" selected={selected === c.id} onSelect={onSelect} />
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
