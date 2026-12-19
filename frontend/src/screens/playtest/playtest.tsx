import { ChevronDown, Minus, Plus, Settings, X } from "lucide-react"
import { useState } from "react"

import { Button } from "@/components/ui/button"
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { cardImage } from "@/lib/card-image"

import { CardTile } from "./card-tile"
import { Hand } from "./hand"
import { usePlaytest } from "./playtest-context"
import { ActionsMenu, QuickActions } from "./toolbar"
import type { TableCard } from "./types"

const label = "h-7 gap-1 px-1.5 text-xs font-medium"

/** A pile: its name and count open a menu, and its top card lies in a recessed slot. The slot's size follows the
 *  window's height (.zone-slot), so the four piles always fit. */
function Pile({ name, cards, faceDown, count = true, onPoint }: { name: string; cards: TableCard[]; faceDown?: boolean; count?: boolean; onPoint: (id: string | null) => void }) {
  const top = cards.at(-1)
  const shown = top && !faceDown && !top.faceDown && top.image
  return (
    <div className="flex flex-col items-end">
      <Button variant="ghost" className={label}>
        {name}
        {count && <span className="font-normal text-muted-foreground tabular-nums">({cards.length})</span>}
        {count && <ChevronDown strokeWidth={1.5} className="text-muted-foreground" />}
      </Button>
      <Button
        variant="ghost"
        aria-label={shown ? `${name}: ${top.name} on top` : name}
        className="zone-slot relative overflow-hidden rounded-lg border border-input bg-card/85 p-0 shadow-inner backdrop-blur-sm"
        onPointerEnter={() => shown && onPoint(top.id)}
        onPointerLeave={() => onPoint(null)}
      >
        {shown ? <img src={cardImage(top.image!)} alt="" className="size-full object-cover" /> : top ? <span className="absolute inset-1.5 rounded-md border border-input" /> : null}
      </Button>
    </div>
  )
}

/** The playtest table, static for now (step 1). The battlefield is the whole window, like a playmat. Everything else
 *  floats on it: a glass top bar, the four piles down the right edge, and the hand along the bottom. With more than
 *  one deck at the table, the deck's name switches seats. Pointing at a card shows it large beside the piles.
 *  Every game action arrives in step 2. */
export function Playtest({ onClose }: { onClose: () => void }) {
  // ?actions on the address pins the menu open, for screenshots.
  const pinned = window.location.search.includes("actions") || undefined
  // The table is built anew each time the section opens, so a newly dealt deck is picked up here.
  const { game: dealt } = usePlaytest()
  const [game, setGame] = useState(dealt)
  const [selected, setSelected] = useState<string | null>(null)
  const [pointed, setPointed] = useState<string | null>(null)
  const mine = game.seats.find((s) => s.id === game.viewing) ?? game.seats[0]
  // How far the board reaches, in card widths.
  const reach = { x: Math.max(0, ...mine.zones.battlefield.map((c) => c.x ?? 0)), y: Math.max(0, ...mine.zones.battlefield.map((c) => c.y ?? 0)) }
  const preview = Object.values(mine.zones)
    .flat()
    .find((c) => c.id === pointed && !c.faceDown && c.image)

  return (
    <div className="playmat table-grid fixed inset-0 z-50 overflow-hidden bg-background">
      {/* The battlefield: the whole window, under everything else. When the board is bigger than the window (zoomed
          in, or a small window) it scrolls, with room at the right and the bottom to bring any card out from under
          the piles and the hand. */}
      <div className="absolute inset-0 overflow-auto">
        <div className="relative" style={{ width: `calc(var(--card-w) * ${reach.x + 1.6} + var(--piles-w) + 2rem)`, height: `calc(3.5rem + var(--card-w) * ${reach.y + 1.8} + var(--hand-w) * 0.8)` }}>
          {mine.zones.battlefield.map((c) => (
            <div key={c.id} className="absolute" style={{ left: `calc(var(--card-w) * ${c.x ?? 0})`, top: `calc(3.5rem + var(--card-w) * ${c.y ?? 0})` }} onPointerEnter={() => setPointed(c.id)} onPointerLeave={() => setPointed(null)}>
              <CardTile card={c} size="table" free selected={selected === c.id} onSelect={(card) => setSelected(card.id)} />
            </div>
          ))}
        </div>
      </div>

      <header className="absolute inset-x-0 top-0 z-40 flex h-14 items-center gap-2 overflow-x-auto border-b bg-background/75 px-4 backdrop-blur-md">
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" className="-ml-2 min-w-16 shrink gap-2 px-2 text-base xl:min-w-40 font-semibold tracking-tight">
              <span className="truncate">{mine.commander}</span>
              <ChevronDown strokeWidth={1.5} className="text-muted-foreground" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="start" className="w-72">
            {game.seats.map((seat) => (
              <DropdownMenuItem key={seat.id} className="justify-between" onSelect={() => setGame({ ...game, viewing: seat.id })}>
                <span className={seat.id === mine.id ? "font-medium" : undefined}>{seat.commander}</span>
                <span className="text-muted-foreground tabular-nums">{seat.life}</span>
              </DropdownMenuItem>
            ))}
            <DropdownMenuSeparator />
            <DropdownMenuItem disabled={game.seats.length >= 4}>
              <Plus strokeWidth={1.5} />
              Add a deck
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
        <span className="mx-1 h-5 w-px flex-none bg-border max-sm:hidden" />
        <Button variant="ghost" size="icon" aria-label="Life down">
          <Minus strokeWidth={1.5} />
        </Button>
        <span className="w-8 text-center text-lg font-semibold tracking-tight tabular-nums" aria-label="Life total">
          {mine.life}
        </span>
        <Button variant="ghost" size="icon" aria-label="Life up">
          <Plus strokeWidth={1.5} />
        </Button>
        <Button variant="ghost" className="gap-1 px-3 font-normal max-xl:hidden">
          Counters
          <ChevronDown strokeWidth={1.5} className="text-muted-foreground" />
        </Button>
        <span className="px-2 text-sm whitespace-nowrap text-muted-foreground tabular-nums max-sm:hidden">Turn {game.turn}</span>
        <div className="ml-auto flex flex-none items-center gap-1.5">
          <QuickActions />
          <ActionsMenu turn={game.turn} open={pinned} />
          <span className="mx-1 h-5 w-px bg-border" />
          <Tooltip>
            <TooltipTrigger asChild>
              <Button variant="ghost" size="icon" aria-label="Settings" className="max-sm:hidden">
                <Settings strokeWidth={1.5} />
              </Button>
            </TooltipTrigger>
            <TooltipContent>Settings</TooltipContent>
          </Tooltip>
          <Tooltip>
            <TooltipTrigger asChild>
              <Button variant="ghost" size="icon" aria-label="Close" onClick={onClose}>
                <X strokeWidth={1.5} />
              </Button>
            </TooltipTrigger>
            <TooltipContent>Close</TooltipContent>
          </Tooltip>
        </div>
      </header>

      {/* The piles float on the right edge and never move: Command, Library, Graveyard, Exile. In a short window
          they stand two by two (.piles in index.css). */}
      <aside className="piles pointer-events-none absolute top-14 right-3 bottom-0 z-30 *:pointer-events-auto">
        <Pile name="Command" cards={mine.zones.command} count={false} onPoint={setPointed} />
        <Pile name="Library" cards={mine.zones.library} faceDown onPoint={setPointed} />
        <Pile name="Graveyard" cards={mine.zones.graveyard} onPoint={setPointed} />
        <Pile name="Exile" cards={mine.zones.exile} onPoint={setPointed} />
      </aside>

      {/* The card under the pointer, large, just left of the piles. */}
      {preview && <img src={cardImage(preview.image!)} alt={preview.name} className="card-preview pointer-events-none absolute top-18 z-30 aspect-5/7 rounded-xl border object-cover" />}

      <Hand cards={mine.zones.hand} selected={selected} onSelect={(card) => setSelected(card.id)} onPoint={setPointed} />
    </div>
  )
}
