import { ArrowRight, ChevronDown, CopyPlus, Dices, Hand, Hash, Redo2, RotateCcw, ScrollText, Search, Settings, Shuffle, Sparkles, SquareArrowDown, Undo2, Unlock } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuSub,
  DropdownMenuSubContent,
  DropdownMenuSubTrigger,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Kbd } from "@/components/ui/kbd"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"

import { NARROW, PHONE, TIGHT, useMedia } from "./media"
import { Stepper } from "./stepper"
import { useTable, type SeatCounter } from "./store"

const item = "h-10 gap-3 px-3"
const label = "px-3 text-xs font-normal text-muted-foreground"
const DICE = [4, 6, 8, 12, 20]
const SEAT_COUNTERS: [SeatCounter, string][] = [
  ["poison", "Poison"],
  ["energy", "Energy"],
  ["experience", "Experience"],
  ["casts", "Commander casts"],
  ["storm", "Storm count"],
]

/** The seat's own counters and the commander damage it has taken, for the Counters menu (and the Actions menu when
 *  the top bar has no room for Counters). */
export function SeatCounters() {
  const { game, seatCounter, commanderDamage } = useTable()
  const mine = game.seats.find((s) => s.id === game.viewing) ?? game.seats[0]
  const others = game.seats.filter((s) => s.id !== mine.id)
  return (
    <>
      {SEAT_COUNTERS.map(([key, name]) => (
        <Stepper key={key} name={name} n={mine[key]} onStep={(by) => seatCounter(key, by)} />
      ))}
      {others.length > 0 && <DropdownMenuSeparator />}
      {others.length > 0 && <DropdownMenuLabel className={label}>Commander damage taken from</DropdownMenuLabel>}
      {others.map((s) => (
        <Stepper key={s.id} name={s.commander} n={mine.commanderDamage[s.id] ?? 0} onStep={(by) => commanderDamage(s.id, by)} />
      ))}
    </>
  )
}

/** The table's settings, for the Settings menu (and the Actions menu on a phone). A row keeps its menu open. */
export function TableSettings() {
  const { settings, set } = useTable()
  const keep = (e: Event) => e.preventDefault()
  return (
    <>
      <DropdownMenuLabel className={label}>When a turn begins</DropdownMenuLabel>
      <DropdownMenuCheckboxItem className={item} checked={settings.untap} onCheckedChange={(untap) => set({ untap })} onSelect={keep}>
        Untap everything
      </DropdownMenuCheckboxItem>
      <DropdownMenuCheckboxItem className={item} checked={settings.draw} onCheckedChange={(draw) => set({ draw })} onSelect={keep}>
        Draw a card
      </DropdownMenuCheckboxItem>
      <DropdownMenuSeparator />
      <DropdownMenuCheckboxItem className={item} checked={settings.click} onCheckedChange={(click) => set({ click })} onSelect={keep}>
        Tap with a single click
      </DropdownMenuCheckboxItem>
      <DropdownMenuCheckboxItem className={item} checked={settings.snap} onCheckedChange={(snap) => set({ snap })} onSelect={keep}>
        Line dropped cards up on a grid
      </DropdownMenuCheckboxItem>
      <DropdownMenuSeparator />
      <DropdownMenuLabel className={label}>Card size</DropdownMenuLabel>
      <DropdownMenuRadioGroup value={String(settings.scale)} onValueChange={(v) => set({ scale: Number(v) })}>
        {[
          ["0.8", "Small"],
          ["1", "Normal"],
          ["1.25", "Large"],
        ].map(([v, name]) => (
          <DropdownMenuRadioItem key={v} value={v} className={item} onSelect={keep}>
            {name}
          </DropdownMenuRadioItem>
        ))}
      </DropdownMenuRadioGroup>
    </>
  )
}

/** The rest of the turn's actions, in one menu in the top bar. `open` only pins it open for a screenshot. What the
 *  top bar puts away on a narrow window is offered here instead, so every control can still be reached by touch:
 *  Counters below 1280px; the turn number, Undo, Redo and Restart below 816px; and on a phone Draw, Search, Shuffle
 *  and Settings too. */
export function ActionsMenu({ open, onTokens, onLog, onLibrary, onRestart }: { open?: boolean; onTokens: () => void; onLog: () => void; onLibrary: () => void; onRestart: () => void }) {
  const { game, draw, mulligan, untapAll, proliferate, roll, shuffle, undo, redo } = useTable()
  const canUndo = useTable((s) => s.past.length > 0)
  const canRedo = useTable((s) => s.future.length > 0)
  const phone = useMedia(PHONE)
  const tight = useMedia(TIGHT)
  const narrow = useMedia(NARROW)
  return (
    <DropdownMenu open={open}>
      <DropdownMenuTrigger asChild>
        <Button variant="outline" aria-label="Actions" className="gap-2 max-lg:w-10 max-lg:px-0">
          <span className="max-lg:hidden">Actions</span>
          <ChevronDown strokeWidth={1.5} className="text-muted-foreground" />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-64 p-1.5">
        {tight && (
          <>
            <DropdownMenuLabel className={label}>Turn {game.turn}</DropdownMenuLabel>
            {phone && (
              <DropdownMenuItem className={item} onSelect={() => draw()}>
                <SquareArrowDown strokeWidth={1.5} />
                Draw a card
              </DropdownMenuItem>
            )}
            <DropdownMenuItem className={item} disabled={!canUndo} onSelect={undo}>
              <Undo2 strokeWidth={1.5} />
              Undo
            </DropdownMenuItem>
            <DropdownMenuItem className={item} disabled={!canRedo} onSelect={redo}>
              <Redo2 strokeWidth={1.5} />
              Redo
            </DropdownMenuItem>
            {phone && (
              <>
                <DropdownMenuItem className={item} onSelect={onLibrary}>
                  <Search strokeWidth={1.5} />
                  Search the library
                </DropdownMenuItem>
                <DropdownMenuItem className={item} onSelect={shuffle}>
                  <Shuffle strokeWidth={1.5} />
                  Shuffle the library
                </DropdownMenuItem>
              </>
            )}
            <DropdownMenuSeparator />
          </>
        )}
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
        {narrow && (
          <DropdownMenuSub>
            <DropdownMenuSubTrigger className={item}>
              <Hash strokeWidth={1.5} />
              Counters
            </DropdownMenuSubTrigger>
            <DropdownMenuSubContent className="w-64 p-1.5">
              <SeatCounters />
            </DropdownMenuSubContent>
          </DropdownMenuSub>
        )}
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
        {phone && (
          <DropdownMenuSub>
            <DropdownMenuSubTrigger className={item}>
              <Settings strokeWidth={1.5} />
              Settings
            </DropdownMenuSubTrigger>
            <DropdownMenuSubContent className="w-64 p-1.5">
              <TableSettings />
            </DropdownMenuSubContent>
          </DropdownMenuSub>
        )}
        {tight && (
          <DropdownMenuItem className={item} onSelect={onRestart}>
            <RotateCcw strokeWidth={1.5} />
            Restart
          </DropdownMenuItem>
        )}
      </DropdownMenuContent>
    </DropdownMenu>
  )
}

function IconButton({ label, keys, disabled, onClick, children }: { label: string; keys?: string; disabled?: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <Button variant="outline" size="icon" aria-label={label} disabled={disabled} onClick={onClick} className="max-bar:hidden">
          {children}
        </Button>
      </TooltipTrigger>
      <TooltipContent>
        {label} {keys && <Kbd>{keys}</Kbd>}
      </TooltipContent>
    </Tooltip>
  )
}

/** The actions that stand on their own in the top bar, one click each. Their words fold away as the window narrows,
 *  then the buttons themselves move into the Actions menu; on a phone only Next turn stays (a tap on the library
 *  draws). */
export function QuickActions({ onLibrary, onRestart }: { onLibrary: () => void; onRestart: () => void }) {
  const { draw, nextTurn, shuffle, undo, redo } = useTable()
  const canUndo = useTable((s) => s.past.length > 0)
  const canRedo = useTable((s) => s.future.length > 0)
  return (
    <>
      <Button variant="outline" aria-label="Draw" className="max-wide:w-10 max-wide:px-0 max-sm:hidden" onClick={() => draw()}>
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
      <Button variant="outline" aria-label="Restart" className="max-wide:w-10 max-wide:px-0 max-bar:hidden" onClick={onRestart}>
        <RotateCcw strokeWidth={1.5} />
        <span className="max-wide:hidden">Restart</span>
      </Button>
    </>
  )
}
