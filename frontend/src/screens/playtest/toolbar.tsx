import { ArrowRight, ChevronDown, ChevronsUp, CopyPlus, Dices, Hand, Redo2, RotateCcw, ScrollText, Search, Shuffle, SquareArrowDown, Undo2, type LucideIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Kbd } from "@/components/ui/kbd"

type Tool = { label: string; icon: LucideIcon; keys?: string; menu?: boolean }

// Mulligan becomes Restart once turn 1 has begun.
const tools = (turn: number): Tool[] => [
  { label: "Collapse", icon: ChevronsUp },
  turn > 1 ? { label: "Restart", icon: RotateCcw } : { label: "Mulligan", icon: Hand, keys: "M" },
  { label: "Dice", icon: Dices, menu: true },
  { label: "Tokens", icon: CopyPlus, menu: true },
  { label: "Shuffle", icon: Shuffle, keys: "S" },
  { label: "Library", icon: Search, keys: "F" },
  { label: "Draw", icon: SquareArrowDown, keys: "D" },
]

const row = "w-full justify-start"

/** The column of actions on the right edge of the battlefield. */
export function Toolbar({ turn }: { turn: number }) {
  return (
    <div className="absolute top-3 right-3 flex w-44 flex-col gap-1" role="toolbar" aria-label="Game actions" aria-orientation="vertical">
      {tools(turn).map(({ label, icon: Icon, keys, menu }) => (
        <Button key={label} variant="secondary" className={row}>
          <Icon strokeWidth={1.5} />
          {label}
          {menu && <ChevronDown strokeWidth={1.5} className="ml-auto text-muted-foreground" />}
          {keys && <Kbd className="ml-auto">{keys}</Kbd>}
        </Button>
      ))}
      <Button className={row}>
        <ArrowRight strokeWidth={1.5} />
        Next turn
        <Kbd className="ml-auto">Space</Kbd>
      </Button>
      <span className="h-3" />
      <Button variant="secondary" className={row}>
        <Undo2 strokeWidth={1.5} />
        Undo
      </Button>
      <Button variant="secondary" className={row} disabled>
        <Redo2 strokeWidth={1.5} />
        Redo
      </Button>
      <Button variant="secondary" className={row}>
        <ScrollText strokeWidth={1.5} />
        Game log
      </Button>
    </div>
  )
}
