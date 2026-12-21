import { Minus, Plus } from "lucide-react"

import { Button } from "@/components/ui/button"

/** A number with a step down and a step up, in a menu. */
export function Stepper({ name, n, floor = 0, onStep }: { name: string; n: number; /** The number can't go under this. */ floor?: number; onStep: (by: number) => void }) {
  return (
    <div className="flex h-10 items-center gap-1 pl-3">
      <span className="flex-1 truncate text-sm">{name}</span>
      <Button variant="ghost" size="icon" aria-label={`${name} down`} disabled={n <= floor} onClick={() => onStep(-1)}>
        <Minus strokeWidth={1.5} />
      </Button>
      <span className="w-6 text-center text-sm font-medium tabular-nums">{n}</span>
      <Button variant="ghost" size="icon" aria-label={`${name} up`} onClick={() => onStep(1)}>
        <Plus strokeWidth={1.5} />
      </Button>
    </div>
  )
}
