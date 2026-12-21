import { ArrowRight, ChevronDown, CopyPlus, Dices, Hand, Redo2, RotateCcw, ScrollText, Search, Shuffle, Sparkles, SquareArrowDown, Undo2, Unlock } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuSub,
  DropdownMenuSubContent,
  DropdownMenuSubTrigger,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Kbd } from "@/components/ui/kbd"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"

import { useTable } from "./store"

const item = "h-10 gap-3 px-3"
const DICE = [4, 6, 8, 12, 20]

/** The rest of the turn's actions, in one menu in the top bar. `open` only pins it open for a screenshot. */
export function ActionsMenu({ open, onTokens, onLog }: { open?: boolean; onTokens: () => void; onLog: () => void }) {
  const { game, mulligan, untapAll, proliferate, roll } = useTable()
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
        <DropdownMenuItem className={item} disabled={game.turn > 1} onSelect={mulligan}>
          <Hand strokeWidth={1.5} />
          Mulligan
          <Kbd className="ml-auto">M</Kbd>
        </DropdownMenuItem>
        <DropdownMenuItem className={item} onSelect={untapAll}>
          <Unlock strokeWidth={1.5} />
          Untap everything
          <Kbd className="ml-auto">U</Kbd>
        </DropdownMenuItem>
        <DropdownMenuItem className={item} onSelect={proliferate}>
          <Sparkles strokeWidth={1.5} />
          Proliferate
        </DropdownMenuItem>
        <DropdownMenuSeparator />
        <DropdownMenuSub>
          <DropdownMenuSubTrigger className={item}>
            <Dices strokeWidth={1.5} />
            Dice and coin
          </DropdownMenuSubTrigger>
          <DropdownMenuSubContent className="w-40 p-1.5">
            {DICE.map((d) => (
              <DropdownMenuItem key={d} className={item} onSelect={() => roll(d)}>
                Roll a D{d}
              </DropdownMenuItem>
            ))}
            <DropdownMenuSeparator />
            <DropdownMenuItem className={item} onSelect={() => roll(2)}>
              Flip a coin
            </DropdownMenuItem>
          </DropdownMenuSubContent>
        </DropdownMenuSub>
        <DropdownMenuItem className={item} onSelect={onTokens}>
          <CopyPlus strokeWidth={1.5} />
          Tokens
        </DropdownMenuItem>
        <DropdownMenuSeparator />
        <DropdownMenuItem className={item} onSelect={onLog}>
          <ScrollText strokeWidth={1.5} />
          Game log
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}

function IconButton({ label, keys, disabled, onClick, children }: { label: string; keys?: string; disabled?: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <Button variant="outline" size="icon" aria-label={label} disabled={disabled} onClick={onClick} className="max-sm:hidden">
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
 *  on a phone only Draw and Next turn stay. */
export function QuickActions({ onLibrary, onRestart }: { onLibrary: () => void; onRestart: () => void }) {
  const { draw, nextTurn, shuffle, undo, redo } = useTable()
  const canUndo = useTable((s) => s.past.length > 0)
  const canRedo = useTable((s) => s.future.length > 0)
  return (
    <>
      <Button variant="outline" aria-label="Draw" className="max-wide:w-10 max-wide:px-0" onClick={() => draw()}>
        <SquareArrowDown strokeWidth={1.5} />
        <span className="max-wide:hidden">Draw</span>
      </Button>
      <Button aria-label="Next turn" className="bg-turn text-white hover:bg-turn-hover max-lg:w-10 max-lg:px-0" onClick={nextTurn}>
        <ArrowRight strokeWidth={1.5} />
        <span className="max-lg:hidden">Next turn</span>
      </Button>
      <Button variant="outline" aria-label="Library" className="max-wide:w-10 max-wide:px-0 max-sm:hidden" onClick={onLibrary}>
        <Search strokeWidth={1.5} />
        <span className="max-wide:hidden">Library</span>
      </Button>
      <Button variant="outline" aria-label="Shuffle" className="max-wide:w-10 max-wide:px-0 max-sm:hidden" onClick={shuffle}>
        <Shuffle strokeWidth={1.5} />
        <span className="max-wide:hidden">Shuffle</span>
      </Button>
      <IconButton label="Undo" keys="⌘Z" disabled={!canUndo} onClick={undo}>
        <Undo2 strokeWidth={1.5} />
      </IconButton>
      <IconButton label="Redo" keys="⇧⌘Z" disabled={!canRedo} onClick={redo}>
        <Redo2 strokeWidth={1.5} />
      </IconButton>
      <Button variant="outline" aria-label="Restart" className="max-wide:w-10 max-wide:px-0 max-sm:hidden" onClick={onRestart}>
        <RotateCcw strokeWidth={1.5} />
        <span className="max-wide:hidden">Restart</span>
      </Button>
    </>
  )
}
