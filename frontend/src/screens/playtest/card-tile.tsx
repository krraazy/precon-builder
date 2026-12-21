import { cn } from "cn"

import { Button } from "@/components/ui/button"
import { cardImage } from "@/lib/card-image"

import type { TableCard } from "./types"

type Size = "table" | "hand" | "fill"

const WIDTH: Record<Size, string> = { table: "w-(--card-w)", hand: "w-(--hand-w)", fill: "w-full" }

/** The light round a card's border (.card-glass in index.css), the same on the card under the pointer and on a
 *  highlighted one. Nothing lies over the card's face. */
export function CardGlass({ glow }: { glow?: "pointed" | "picked" }) {
  return <span aria-hidden data-glow={glow} className="card-glass" />
}

/** One card on the table. A tapped card turns in place, and its light turns with it, and so does everything
 *  attached to it (`children`: its counters and its power and toughness), so a tapped card reads as one piece (the
 *  user's ask, 2026-12-21). Face-down cards show the back, and a card with no picture (a token the player made)
 *  shows its name. */
export function CardTile({
  card,
  size = "table",
  selected,
  pointed,
  lifted,
  onClick,
  onDoubleClick,
  children,
}: {
  card: TableCard
  size?: Size
  /** Highlighted: clicked, or caught by the box being drawn. */
  selected?: boolean
  /** The pointer is on it. */
  pointed?: boolean
  /** Being dragged: the card itself fades while its copy follows the pointer. */
  lifted?: boolean
  onClick?: (e: React.MouseEvent) => void
  onDoubleClick?: () => void
  /** Drawn on the card, in its own frame: they turn when it is tapped. */
  children?: React.ReactNode
}) {
  const shown = !card.faceDown && card.image
  return (
    <div data-card={card.id} className={cn("relative flex flex-none touch-none items-center justify-center", WIDTH[size], lifted && "opacity-30")}>
      <div className={cn("relative w-full flex-none transition-transform duration-200 ease-out", card.tapped && "rotate-90")}>
        <Button
          variant="ghost"
          aria-label={card.faceDown ? "Face-down card" : card.tapped ? `${card.name}, tapped` : card.name}
          aria-pressed={selected}
          onClick={onClick}
          onDoubleClick={onDoubleClick}
          className="relative flex aspect-5/7 h-auto w-full flex-none overflow-hidden rounded-md border bg-elevated p-0 active:not-aria-[haspopup]:translate-y-0"
        >
          {shown ? (
            <img src={cardImage(card.image!)} alt="" loading="lazy" draggable={false} className="size-full object-cover" />
          ) : card.faceDown ? (
            <span className="absolute inset-1.5 rounded-sm border border-input" />
          ) : (
            <span className="absolute inset-1.5 flex flex-col items-center justify-center gap-1 rounded-sm border border-input p-1 text-center text-xs font-medium whitespace-normal">
              {card.name}
              {card.token && <span className="font-normal text-muted-foreground">Token</span>}
            </span>
          )}
        </Button>
        <CardGlass glow={selected ? "picked" : pointed ? "pointed" : undefined} />
        {card.token && shown && <span className="pointer-events-none absolute top-1 left-1 rounded-sm border bg-card px-1 text-xs text-muted-foreground">Copy</span>}
        {children}
      </div>
    </div>
  )
}
