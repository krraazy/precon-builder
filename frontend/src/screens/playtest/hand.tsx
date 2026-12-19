import { cn } from "cn"
import { ChevronDown } from "lucide-react"
import { useState } from "react"

import { Button } from "@/components/ui/button"

import { CardTile } from "./card-tile"
import type { TableCard } from "./types"

/** The hand floats over the bottom of the battlefield, cards overlapping like a fan held flat. The card under the
 *  pointer lifts clear and its neighbours step aside. Only the cards take clicks: the battlefield around them stays
 *  live. */
export function Hand({ cards, selected, onSelect, onPoint }: { cards: TableCard[]; selected: string | null; onSelect: (card: TableCard) => void; onPoint: (id: string | null) => void }) {
  const [over, setOver] = useState<number | null>(null)
  // The more cards, the tighter the overlap, so the hand never grows past 46% of the window. All in CSS, so it
  // follows the window as it is resized.
  const overlap = cards.length > 1 ? `min(var(--hand-w) * -0.2, (46vw - var(--hand-w)) / ${cards.length - 1} - var(--hand-w))` : "0px"
  return (
    <div className="pointer-events-none absolute inset-x-0 bottom-0 z-30 flex justify-center pr-(--slot-w)">
      <div className="flex flex-col items-start gap-2">
        <Button variant="outline" className="pointer-events-auto h-8 translate-y-5 gap-1 bg-card/85 px-2 text-sm font-medium backdrop-blur-sm">
          Hand
          <span className="font-normal text-muted-foreground tabular-nums">({cards.length})</span>
          <ChevronDown strokeWidth={1.5} className="text-muted-foreground" />
        </Button>
        <div className="flex translate-y-1/4">
          {cards.map((c, i) => {
            const shift = over === null || over === i ? 0 : i < over ? -0.18 : 0.18
            return (
              <div
                key={c.id}
                className={cn("pointer-events-auto transition-transform duration-200 ease-out", over === i ? "z-50 scale-110" : "z-0")}
                style={{ marginLeft: i ? `calc(${overlap})` : 0, translate: `calc(var(--hand-w) * ${shift}) calc(var(--hand-w) * ${over === i ? -0.46 : 0})` }}
                onPointerEnter={() => {
                  setOver(i)
                  onPoint(c.id)
                }}
                onPointerLeave={() => {
                  setOver(null)
                  onPoint(null)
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
