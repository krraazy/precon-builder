import { cn } from "cn"
import { Button } from "@/components/ui/button"
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu"

import { Stepper } from "./stepper"
import { useTable } from "./store"
import { stats, type TableCard } from "./types"

/** Power, toughness and damage, each with a step either way. A card with no numbers yet reads 0/0. */
export function StatSteppers({ card }: { card: TableCard }) {
  const { stat } = useTable()
  const s = stats(card) ?? { power: 0, toughness: 0, damage: 0 }
  return (
    <>
      <Stepper name="Power" n={s.power} floor={-99} onStep={(by) => stat(card.id, "power", by)} />
      <Stepper name="Toughness" n={s.toughness} floor={-99} onStep={(by) => stat(card.id, "toughness", by)} />
      <Stepper name="Damage" n={s.damage} onStep={(by) => stat(card.id, "damage", by)} />
    </>
  )
}

/** A creature's numbers at the bottom right of its card: power, then toughness (what is left of it once damage is
 *  marked, over a bar that empties). Clicking it opens the steppers, so a fight is a few clicks with no menu to dig through. */
export function Stats({ card }: { card: TableCard }) {
  const resetStats = useTable((t) => t.resetStats)
  const s = stats(card)
  if (!s) return null
  const hurt = s.damage > 0
  const dead = s.left <= 0
  const share = s.toughness > 0 ? Math.max(0, Math.min(1, s.left / s.toughness)) : 0
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          variant="outline"
          aria-label={`${card.name}: ${s.power} power, ${s.left} of ${s.toughness} toughness left`}
          // The badge is pressed, never dragged: the card under it stays put.
          onPointerDown={(e) => e.stopPropagation()}
          onDoubleClick={(e) => e.stopPropagation()}
          className="absolute right-0.5 bottom-0.5 z-10 h-7 min-w-12 justify-center gap-2.5 overflow-hidden rounded-md border-input !bg-card px-2 py-0 text-sm font-semibold tabular-nums hover:!bg-elevated"
        >
          <span>{s.power}</span>
          <span className={cn(dead ? "text-fail" : hurt && "text-warn")}>{hurt ? s.left : s.toughness}</span>
          {/* Damage marked this turn: what is left of its toughness, as a bar that empties. */}
          {hurt && (
            <span className="absolute inset-x-0 bottom-0 h-0.5 bg-border">
              <span className={cn("block h-full transition-[width] duration-200", dead ? "bg-fail" : "bg-warn")} style={{ width: `${share * 100}%` }} />
            </span>
          )}
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-60 p-1.5" onPointerDown={(e) => e.stopPropagation()}>
        <StatSteppers card={card} />
        <DropdownMenuSeparator />
        <DropdownMenuItem className="h-10 px-3" disabled={!s.changed && !hurt} onSelect={() => resetStats(card.id)}>
          Back to the printed numbers
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
