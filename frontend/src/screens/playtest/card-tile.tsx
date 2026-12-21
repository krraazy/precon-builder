import { cn } from "cn"

import { Button } from "@/components/ui/button"
import { cardImage } from "@/lib/card-image"

import type { TableCard } from "./types"

type Size = "table" | "hand" | "fill"

const WIDTH: Record<Size, string> = { table: "w-(--card-w)", hand: "w-(--hand-w)", fill: "w-full" }

/** One card on the table. A tapped card turns in place. Face-down cards show the back, and a card with no picture
 *  (a token the player made) shows its name. */
export function CardTile({ card, size = "table", selected, lifted, onClick, onDoubleClick }: { card: TableCard; size?: Size; selected?: boolean; /** Being dragged: the card itself fades while its copy follows the pointer. */ lifted?: boolean; onClick?: (e: React.MouseEvent) => void; onDoubleClick?: () => void }) {
  const shown = !card.faceDown && card.image
  return (
    <div data-card={card.id} className={cn("relative flex flex-none touch-none items-center justify-center", WIDTH[size], lifted && "opacity-30")}>
      <Button
        variant="ghost"
        aria-label={card.faceDown ? "Face-down card" : card.tapped ? `${card.name}, tapped` : card.name}
        aria-pressed={selected}
        onClick={onClick}
        onDoubleClick={onDoubleClick}
        className={cn(
          "relative aspect-5/7 h-auto w-full flex-none overflow-hidden rounded-md border bg-elevated p-0 transition-transform duration-200 ease-out active:not-aria-[haspopup]:translate-y-0",
          card.tapped && "rotate-90",
          selected && "ring-2 ring-foreground",
        )}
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
      {!!card.counters?.length && (
        <span className="pointer-events-none absolute right-1 bottom-1 flex flex-col items-end gap-0.5">
          {card.counters.map((c) => (
            <span key={c.label} className="rounded-sm border bg-card px-1.5 py-0.5 text-xs font-medium whitespace-nowrap tabular-nums">
              {c.label} ×{c.n}
            </span>
          ))}
        </span>
      )}
      {card.token && shown && <span className="pointer-events-none absolute top-1 left-1 rounded-sm border bg-card px-1 text-xs text-muted-foreground">Copy</span>}
    </div>
  )
}
