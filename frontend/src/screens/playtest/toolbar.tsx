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
        <Button variant="outline" aria-label="Actions" className="gap-2 max-lg:w-10 max-lg:px-0">
          <span className="max-lg:hidden">Actions</span>
          <ChevronDown strokeWidth={1.5} className="text-muted-foreground" />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-64 p-1.5">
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
        <Button variant="outline" size="icon" aria-label={label} disabled={disabled} className="max-sm:hidden">
          {children}
        </Button>
      </TooltipTrigger>
      <TooltipContent>
        {label} {keys && <Kbd>{keys}</Kbd>}
      </TooltipContent>
    </Tooltip>
  )
}

/** The actions that stand on their own in the top bar, one click each. Their words fold away as the window narrows;
 *  on a phone only Draw and Next turn stay, and the rest are reached from the Actions menu. */
export function QuickActions() {
  return (
    <>
      <Button variant="outline" aria-label="Draw" className="max-wide:w-10 max-wide:px-0">
        <SquareArrowDown strokeWidth={1.5} />
        <span className="max-wide:hidden">Draw</span>
      </Button>
      <Button aria-label="Next turn" className="max-lg:w-10 max-lg:px-0">
        <ArrowRight strokeWidth={1.5} />
        <span className="max-lg:hidden">Next turn</span>
      </Button>
      <Button variant="outline" aria-label="Library" className="max-wide:w-10 max-wide:px-0 max-sm:hidden">
        <Search strokeWidth={1.5} />
        <span className="max-wide:hidden">Library</span>
      </Button>
      <Button variant="outline" aria-label="Shuffle" className="max-wide:w-10 max-wide:px-0 max-sm:hidden">
        <Shuffle strokeWidth={1.5} />
        <span className="max-wide:hidden">Shuffle</span>
      </Button>
      <IconButton label="Undo" keys="⌘Z">
        <Undo2 strokeWidth={1.5} />
      </IconButton>
      <IconButton label="Redo" keys="⇧⌘Z" disabled>
        <Redo2 strokeWidth={1.5} />
      </IconButton>
      <Button variant="outline" aria-label="Restart" className="max-wide:w-10 max-wide:px-0 max-sm:hidden">
        <RotateCcw strokeWidth={1.5} />
        <span className="max-wide:hidden">Restart</span>
      </Button>
    </>
  )
}
