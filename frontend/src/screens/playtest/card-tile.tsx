import { cn } from "cn"

import { Button } from "@/components/ui/button"
import { cardImage } from "@/lib/card-image"

import type { TableCard } from "./types"

type Size = "sm" | "md" | "lg" | "xl" | "table" | "hand"

const WIDTH: Record<Size, string> = { sm: "w-10", md: "w-20", lg: "w-24", xl: "w-28", table: "w-(--card-w)", hand: "w-(--hand-w)" }
/** A tapped card lies on its side: its box is as wide as the card is tall, so neighbours don't overlap. */
const TAPPED_BOX: Record<Size, string> = { sm: "size-14", md: "size-28", lg: "size-32", xl: "size-40", table: "w-(--card-w)", hand: "w-(--hand-w)" }

/** One card on the table. Face-down and unseen cards show the back. */
export function CardTile({ card, size = "md", selected, onSelect, className, free }: { card: TableCard; size?: Size; selected?: boolean; onSelect?: (card: TableCard) => void; className?: string; /** On the free battlefield a tapped card turns in place. */ free?: boolean }) {
  const shown = !card.faceDown && card.image
  const small = size === "sm"
  return (
    <div className={cn("relative flex flex-none items-center justify-center", card.tapped && !free ? TAPPED_BOX[size] : WIDTH[size], className)}>
      <Button
        variant="ghost"
        aria-label={card.faceDown ? "Face-down card" : card.tapped ? `${card.name}, tapped` : card.name}
        aria-pressed={selected}
        onClick={() => onSelect?.(card)}
        className={cn(
          "relative aspect-5/7 h-auto flex-none overflow-hidden border bg-elevated p-0 transition-transform",
          WIDTH[size],
          small ? "rounded-sm" : "rounded-md",
          card.tapped && "rotate-90",
          selected && "ring-1 ring-foreground",
        )}
      >
        {shown ? (
          <img src={cardImage(card.image!)} alt="" loading="lazy" className="size-full object-cover" />
        ) : (
          <span className={cn("absolute border border-input", small ? "inset-0.5 rounded-sm" : "inset-1.5 rounded-sm")} />
        )}
      </Button>
      {card.counters?.map((c) => (
        <span key={c.label} className={cn("pointer-events-none absolute rounded-sm border bg-card font-medium whitespace-nowrap tabular-nums", small ? "right-0 bottom-0 px-1 text-xs" : "right-1 bottom-1 px-1.5 py-0.5 text-xs")}>
          {small ? c.n : `${c.label} ×${c.n}`}
        </span>
      ))}
    </div>
  )
}
