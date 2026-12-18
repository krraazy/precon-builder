import { cn } from "cn"
import { ChevronDown } from "lucide-react"
import { useState } from "react"

import { Button } from "@/components/ui/button"

import { CardTile } from "./card-tile"
import type { TableCard } from "./types"

const CARD = 112 // w-28
const WIDEST = 640

/** The hand floats over the bottom of the battlefield, cards overlapping like a fan held flat. The card under the
 *  pointer lifts clear and its neighbours step aside. Only the cards take clicks: the battlefield around them stays
 *  live. */
export function Hand({ cards, selected, onSelect, onPoint }: { cards: TableCard[]; selected: string | null; onSelect: (card: TableCard) => void; onPoint: (id: string | null) => void }) {
  const [over, setOver] = useState<number | null>(null)
  // The more cards, the tighter the overlap, so the hand never grows past its width.
  const step = cards.length > 1 ? Math.min(CARD - 24, (WIDEST - CARD) / (cards.length - 1)) : CARD
  return (
    <div className="pointer-events-none absolute inset-x-0 bottom-0 z-30 flex justify-center pr-40">
      <div className="flex flex-col items-start gap-2">
        <Button variant="outline" className="pointer-events-auto h-8 translate-y-5 gap-1 bg-card/85 px-2 text-sm font-medium backdrop-blur-sm">
          Hand
          <span className="font-normal text-muted-foreground tabular-nums">({cards.length})</span>
          <ChevronDown strokeWidth={1.5} className="text-muted-foreground" />
        </Button>
        <div className="flex translate-y-7">
          {cards.map((c, i) => {
            const shift = over === null || over === i ? 0 : i < over ? -20 : 20
            return (
              <div
                key={c.id}
                className={cn("pointer-events-auto transition-transform duration-200 ease-out", over === i ? "z-50 scale-110" : "z-0")}
                style={{ marginLeft: i ? step - CARD : 0, translate: `${shift}px ${over === i ? -52 : 0}px` }}
                onPointerEnter={() => {
                  setOver(i)
                  onPoint(c.id)
                }}
                onPointerLeave={() => {
                  setOver(null)
                  onPoint(null)
                }}
              >
                <CardTile card={c} size="xl" selected={selected === c.id} onSelect={onSelect} />
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
