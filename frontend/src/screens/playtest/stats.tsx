import { cn } from "cn"
import { Heart, Sword } from "lucide-react"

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

/** A creature's numbers on its card: power and what is left of its toughness, over a bar that empties as damage is
 *  marked. Clicking it opens the steppers, so a fight is a few clicks with no menu to dig through. */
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
          className="absolute inset-x-0.5 bottom-0.5 z-10 h-7 justify-between gap-1 overflow-hidden rounded-sm border-input !bg-card px-1.5 py-0 text-xs font-semibold tabular-nums hover:!bg-elevated"
        >
          <span className="flex items-center gap-0.5">
            <Sword strokeWidth={1.5} className="size-3 text-muted-foreground" />
            {s.power}
          </span>
          <span className={cn("flex items-center gap-0.5", dead ? "text-fail" : hurt && "text-warn")}>
            <Heart strokeWidth={1.5} className="size-3" />
            {hurt ? `${s.left}/${s.toughness}` : s.toughness}
          </span>
          {/* What is left of its toughness, as a bar that empties with damage. */}
          <span className="absolute inset-x-0 bottom-0 h-1 bg-border">
            <span className={cn("block h-full transition-[width] duration-200", dead ? "bg-fail" : hurt ? "bg-warn" : "bg-pass")} style={{ width: `${share * 100}%` }} />
          </span>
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
