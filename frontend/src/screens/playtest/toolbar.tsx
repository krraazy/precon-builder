import { ArrowRight, ChevronDown, CopyPlus, Dices, Hand, Redo2, RotateCcw, ScrollText, Search, Shuffle, SquareArrowDown, Undo2 } from "lucide-react"

import { Button } from "@/components/ui/button"
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu"
import { Kbd } from "@/components/ui/kbd"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"

const item = "h-10 gap-3 px-3"

/** The turn's actions, in one menu in the top bar. `open` only pins it open for a screenshot. */
export function ActionsMenu({ turn, open }: { turn: number; open?: boolean }) {
  return (
    <DropdownMenu open={open}>
      <DropdownMenuTrigger asChild>
        <Button variant="secondary" className="gap-2">
          Actions
          <ChevronDown strokeWidth={1.5} className="text-muted-foreground" />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-64 p-1.5">
        <DropdownMenuItem className={item}>
          <ArrowRight strokeWidth={1.5} />
          Next turn
          <Kbd className="ml-auto">Space</Kbd>
        </DropdownMenuItem>
        <DropdownMenuItem className={item}>
          <SquareArrowDown strokeWidth={1.5} />
          Draw
          <Kbd className="ml-auto">D</Kbd>
        </DropdownMenuItem>
        {/* A mulligan is only on offer before turn 1 has been played. */}
        <DropdownMenuItem className={item} disabled={turn > 1}>
          <Hand strokeWidth={1.5} />
          Mulligan
          <Kbd className="ml-auto">M</Kbd>
        </DropdownMenuItem>
        <DropdownMenuSeparator />
        <DropdownMenuItem className={item}>
          <Dices strokeWidth={1.5} />
          Dice and coin
        </DropdownMenuItem>
        <DropdownMenuItem className={item}>
          <CopyPlus strokeWidth={1.5} />
          Tokens
        </DropdownMenuItem>
        <DropdownMenuSeparator />
        <DropdownMenuItem className={item}>
          <ScrollText strokeWidth={1.5} />
          Game log
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}

function IconButton({ label, keys, disabled, children }: { label: string; keys?: string; disabled?: boolean; children: React.ReactNode }) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <Button variant="outline" size="icon" aria-label={label} disabled={disabled}>
          {children}
        </Button>
      </TooltipTrigger>
      <TooltipContent>
        {label} {keys && <Kbd>{keys}</Kbd>}
      </TooltipContent>
    </Tooltip>
  )
}

/** The actions that stand on their own in the top bar, one click each. */
export function QuickActions() {
  return (
    <>
      <Button variant="outline">
        <Search strokeWidth={1.5} />
        Library
      </Button>
      <Button variant="outline">
        <Shuffle strokeWidth={1.5} />
        Shuffle
      </Button>
      <IconButton label="Undo" keys="⌘Z">
        <Undo2 strokeWidth={1.5} />
      </IconButton>
      <IconButton label="Redo" keys="⇧⌘Z" disabled>
        <Redo2 strokeWidth={1.5} />
      </IconButton>
      <Button variant="outline">
        <RotateCcw strokeWidth={1.5} />
        Restart
      </Button>
    </>
  )
}
