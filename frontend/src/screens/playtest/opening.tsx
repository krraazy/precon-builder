import { cn } from "cn"
import { useState } from "react"

import { Button } from "@/components/ui/button"

import { CardTile } from "./card-tile"
import { useTable } from "./store"
import type { Seat } from "./types"

/** The opening hand, before the first turn: the cards fanned large over the table, to keep or to shuffle back for a
 *  new seven. With the Commander mulligan (picked when the game is set up) the first mulligan is free and each one
 *  after it puts one card on the bottom of the library; with the London mulligan every one does. The cards to put
 *  on the bottom are picked here by clicking them. The table knows no other rule: this only counts. */
export function OpeningHand({ seat }: { seat: Seat }) {
  const { mulligan, keep } = useTable()
  const free = (useTable((t) => t.game.rules?.mulligan) ?? "commander") === "commander" ? 1 : 0
  const [bottom, setBottom] = useState<string[]>([])
  const [over, setOver] = useState<string | null>(null)
  const hand = seat.zones.hand
  const owed = Math.min(hand.length, Math.max(0, (seat.mulligans ?? 0) - free))
  // Only cards still in this hand count: a mulligan deals new ones.
  const marked = bottom.filter((id) => hand.some((c) => c.id === id))
  const half = (hand.length - 1) / 2 || 1
  return (
    <div role="dialog" aria-label="Opening hand" className="absolute inset-0 z-50 flex flex-col items-center justify-center gap-8 bg-background/85 px-6 backdrop-blur-sm">
      <div className="flex flex-col items-center gap-1 text-center">
        <h2 className="text-2xl font-semibold">Opening hand</h2>
        <p className="text-sm text-muted-foreground">{seat.commander}</p>
      </div>
      {/* Dealt again after each mulligan, so the new seven fans out afresh. */}
      <div key={seat.mulligans ?? 0} className="opening-fan flex justify-center" onPointerLeave={() => setOver(null)}>
        {hand.map((c, i) => {
          const t = (i - (hand.length - 1) / 2) / half
          const up = over === c.id
          const down = marked.includes(c.id)
          return (
            <div
              key={c.id}
              className={cn("opening-card relative w-(--open-w) origin-bottom", up ? "z-10" : "z-0")}
              style={{ marginLeft: i ? "calc(var(--open-w) * -0.22)" : 0, rotate: `${t * 9}deg`, translate: `0 calc(var(--open-w) * ${t * t * 0.1})`, "--i": i } as React.CSSProperties}
              onPointerEnter={() => setOver(c.id)}
            >
              <div className={cn("hand-card origin-bottom rounded-md", down && "opacity-40")} style={{ rotate: up ? `${-t * 9}deg` : "0deg", translate: up ? "0 -8%" : "0 0", scale: up ? "1.08" : "1" }}>
                <CardTile card={c} size="fill" selected={down} pointed={up} onClick={() => owed > 0 && setBottom(down ? marked.filter((id) => id !== c.id) : [...marked, c.id].slice(-owed))} />
              </div>
              {down && <span className="pointer-events-none absolute inset-x-0 top-2 z-20 mx-auto w-fit rounded-sm border bg-card px-2 py-0.5 text-xs font-medium">Bottom</span>}
            </div>
          )
        })}
      </div>
      <div className="flex flex-col items-center gap-3">
        <div className="flex gap-3">
          <Button variant="outline" size="lg" className="min-w-36" disabled={!seat.zones.library.length} onClick={mulligan}>
            Mulligan
          </Button>
          <Button size="lg" className="min-w-36" disabled={marked.length < owed} onClick={() => keep(marked.slice(0, owed))}>
            Keep {hand.length - owed}
          </Button>
        </div>
        <p className="h-5 text-sm text-muted-foreground">
          {owed > 0
            ? marked.length < owed
              ? `Click ${owed - marked.length === 1 ? "a card" : `${owed - marked.length} cards`} to put on the bottom of your library.`
              : `${owed === 1 ? "That card goes" : `Those ${owed} cards go`} on the bottom of your library.`
            : (seat.mulligans ?? 0) === 0 && free
              ? "The first mulligan is free."
              : "Your next mulligan puts one card on the bottom of your library."}
        </p>
      </div>
    </div>
  )
}
