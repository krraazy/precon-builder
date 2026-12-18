import { Layers, Rows3 } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"

import { CardTile } from "./card-tile"
import { MANA, type Seat, type TableCard } from "./types"

export type Pick = { selected: string | null; onSelect: (card: TableCard) => void }

/** The free battlefield: cards lie wherever the player put them, over a dot grid. The line between spells and lands
 *  is only a guide and can be turned off in Settings. */
export function Battlefield({ seat, divider = true, ...pick }: { seat: Seat; divider?: boolean } & Pick) {
  return (
    <div className="table-grid relative min-h-0 flex-1 overflow-hidden rounded-xl border bg-card">
      {divider && <div className="absolute inset-x-0 top-41 border-t border-dashed" />}
      {seat.zones.battlefield.map((c) => (
        <div key={c.id} className="absolute" style={{ left: c.x, top: c.y }}>
          <CardTile card={c} free selected={pick.selected === c.id} onSelect={pick.onSelect} />
        </div>
      ))}
      <ManaPool seat={seat} />
    </div>
  )
}

/** Floating mana, one button per color. It empties itself when the phase or the turn changes. */
function ManaPool({ seat }: { seat: Seat }) {
  return (
    <div className="absolute bottom-3 left-1/2 flex -translate-x-1/2 items-center gap-1 rounded-xl border bg-background p-1" role="group" aria-label="Mana pool">
      <span className="px-2 text-xs font-medium text-muted-foreground">Mana</span>
      {MANA.map((color) => (
        <Button key={color} variant={seat.mana[color] ? "secondary" : "ghost"} className="gap-1.5 px-2.5" aria-label={`${color} mana: ${seat.mana[color]}`}>
          <span className="text-xs font-medium text-muted-foreground">{color}</span>
          <span className="w-3 text-center font-medium tabular-nums">{seat.mana[color]}</span>
        </Button>
      ))}
    </div>
  )
}

/** A pile shows its top card and how many cards are in it. */
function Pile({ label, cards, faceDown, note, ...pick }: { label: string; cards: TableCard[]; faceDown?: boolean; note?: string } & Pick) {
  const top = cards.at(-1)
  return (
    <div className="flex w-20 flex-none flex-col gap-1.5">
      <div className="flex items-baseline justify-between text-xs font-medium text-muted-foreground">
        <span>{label}</span>
        <span className="tabular-nums">{cards.length}</span>
      </div>
      <div className="relative">
        {top ? <CardTile card={faceDown ? { ...top, faceDown: true } : top} selected={pick.selected === top.id} onSelect={pick.onSelect} /> : <div className="aspect-5/7 w-20 rounded-md border border-dashed" />}
        {note && <span className="pointer-events-none absolute right-1 bottom-1 rounded-sm border bg-card px-1.5 py-0.5 text-xs font-medium whitespace-nowrap tabular-nums">{note}</span>}
      </div>
    </div>
  )
}

/** The bottom dock: the hand on the left, the four piles on the right. */
export function Dock({ seat, ...pick }: { seat: Seat } & Pick) {
  const tax = seat.casts * 2
  return (
    <footer className="flex flex-none items-end gap-4 rounded-xl border bg-card p-4">
      <div className="flex min-w-0 flex-1 flex-col gap-1.5">
        <div className="flex h-4 items-center gap-2 text-xs font-medium text-muted-foreground">
          <span>
            Hand <span className="tabular-nums">({seat.zones.hand.length})</span>
          </span>
        </div>
        <div className="flex items-end gap-2">
          <div className="flex min-w-0 flex-1 -space-x-8 overflow-x-auto p-px">
            {seat.zones.hand.map((c) => (
              <CardTile key={c.id} card={c} selected={pick.selected === c.id} onSelect={pick.onSelect} />
            ))}
          </div>
          <div className="flex flex-none flex-col gap-1">
            <Tooltip>
              <TooltipTrigger asChild>
                <Button variant="ghost" size="icon" aria-label="Fan the hand">
                  <Layers strokeWidth={1.5} />
                </Button>
              </TooltipTrigger>
              <TooltipContent side="left">Fan the hand</TooltipContent>
            </Tooltip>
            <Tooltip>
              <TooltipTrigger asChild>
                <Button variant="secondary" size="icon" aria-label="Lay the hand flat" aria-pressed>
                  <Rows3 strokeWidth={1.5} />
                </Button>
              </TooltipTrigger>
              <TooltipContent side="left">Lay the hand flat</TooltipContent>
            </Tooltip>
          </div>
        </div>
      </div>
      <span className="h-28 w-px flex-none bg-border" />
      <Pile label="Library" cards={seat.zones.library} faceDown {...pick} />
      <Pile label="Graveyard" cards={seat.zones.graveyard} {...pick} />
      <Pile label="Exile" cards={seat.zones.exile} {...pick} />
      <Pile label="Command" cards={seat.zones.command} note={tax ? `Tax ${tax}` : undefined} {...pick} />
    </footer>
  )
}
