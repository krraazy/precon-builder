import { ArrowRight, ChevronsRight, CopyPlus, Dices, Download, Redo2, RotateCcw, Search, Shuffle, Undo2, type LucideIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Kbd } from "@/components/ui/kbd"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"

type Tool = { label: string; icon: LucideIcon; keys?: string }

// Mulligan becomes Restart once turn 1 has begun.
const tools = (turn: number): Tool[] => [
  { label: "Hide the toolbar", icon: ChevronsRight },
  turn > 1 ? { label: "Restart", icon: RotateCcw } : { label: "Mulligan", icon: RotateCcw, keys: "M" },
  { label: "Dice and coin", icon: Dices },
  { label: "Tokens", icon: CopyPlus },
  { label: "Shuffle", icon: Shuffle, keys: "S" },
  { label: "Search the library", icon: Search, keys: "F" },
  { label: "Draw", icon: Download, keys: "D" },
  { label: "Undo", icon: Undo2, keys: "⌘Z" },
  { label: "Redo", icon: Redo2, keys: "⇧⌘Z" },
]

/** The floating column of actions on the right edge of the battlefield. */
export function Toolbar({ turn }: { turn: number }) {
  return (
    <div className="absolute top-3 right-3 flex flex-col gap-1 rounded-xl border bg-background p-1" role="toolbar" aria-label="Game actions" aria-orientation="vertical">
      {tools(turn).map(({ label, icon: Icon, keys }) => (
        <Tooltip key={label}>
          <TooltipTrigger asChild>
            <Button variant="ghost" size="icon" aria-label={label} className={label === "Restart" ? "text-fail" : undefined}>
              <Icon strokeWidth={1.5} />
            </Button>
          </TooltipTrigger>
          <TooltipContent side="left">
            {label} {keys && <Kbd>{keys}</Kbd>}
          </TooltipContent>
        </Tooltip>
      ))}
      <Tooltip>
        <TooltipTrigger asChild>
          <Button size="icon" aria-label="Next turn">
            <ArrowRight strokeWidth={1.5} />
          </Button>
        </TooltipTrigger>
        <TooltipContent side="left">
          Next turn: untap, draw, empty the mana pool <Kbd>Space</Kbd>
        </TooltipContent>
      </Tooltip>
    </div>
  )
}
