import { ChevronDown, Minus, Plus, Settings, X } from "lucide-react"
import { useState } from "react"

import { Button } from "@/components/ui/button"
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { cardImage } from "@/lib/card-image"
import { game as sample } from "@/mocks/game"

import { CardTile } from "./card-tile"
import { ActionsMenu, QuickActions } from "./toolbar"
import type { TableCard } from "./types"

const menuLabel = "h-8 gap-1 px-2 text-sm font-medium"

/** A pile in the dock: its name and count open a menu, its top card shows. */
function Pile({ label, cards, faceDown, count = true, selected, onSelect }: { label: string; cards: TableCard[]; faceDown?: boolean; count?: boolean; selected: string | null; onSelect: (card: TableCard) => void }) {
  const top = cards.at(-1)
  return (
    <div className="flex w-32 flex-none flex-col gap-1">
      <Button variant="ghost" className={`${menuLabel} -ml-2 self-start`}>
        {label}
        {count && <span className="font-normal text-muted-foreground tabular-nums">({cards.length})</span>}
        {count && <ChevronDown strokeWidth={1.5} className="text-muted-foreground" />}
      </Button>
      {top ? <CardTile card={faceDown ? { ...top, faceDown: true } : top} size="lg" selected={selected === top.id} onSelect={onSelect} /> : <div className="aspect-5/7 w-24 rounded-md border bg-card" />}
    </div>
  )
}

/** The playtest table, static for now (step 1). It takes the whole window, like a game: a thin bar with the deck,
 *  life, counters and the turn; one open battlefield; the actions down its right edge; the hand and the piles in the
 *  dock. With more than one deck at the table, the deck's name switches seats. Picking a card and switching seats
 *  work; every game action arrives in step 2. */
export function Playtest({ onClose }: { onClose: () => void }) {
  // ?actions on the address pins the menu open, for screenshots.
  const pinned = window.location.search.includes("actions") || undefined
  const [game, setGame] = useState(sample)
  const [selected, setSelected] = useState<string | null>(() => sample.seats[0].zones.battlefield[3]?.id ?? null)
  const mine = game.seats.find((s) => s.id === game.viewing) ?? game.seats[0]
  const pick = { selected, onSelect: (card: TableCard) => setSelected(card.id) }
  const picked = Object.values(mine.zones)
    .flat()
    .find((c) => c.id === selected && !c.faceDown && c.image)

  return (
    <div className="fixed inset-0 z-50 flex flex-col bg-background">
      <header className="flex h-14 flex-none items-center gap-2 border-b px-4">
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" className="-ml-2 gap-2 px-2 text-base font-semibold tracking-tight">
              {mine.commander}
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
        <span className="mx-2 h-5 w-px bg-border" />
        <Button variant="ghost" size="icon" aria-label="Life down">
          <Minus strokeWidth={1.5} />
        </Button>
        <span className="w-8 text-center text-lg font-semibold tracking-tight tabular-nums" aria-label="Life total">
          {mine.life}
        </span>
        <Button variant="ghost" size="icon" aria-label="Life up">
          <Plus strokeWidth={1.5} />
        </Button>
        <Button variant="ghost" className="gap-1 px-3 font-normal">
          Counters
          <ChevronDown strokeWidth={1.5} className="text-muted-foreground" />
        </Button>
        <span className="px-3 text-sm whitespace-nowrap text-muted-foreground tabular-nums">Turn {game.turn}</span>
        <div className="ml-auto flex items-center gap-2">
          <ActionsMenu turn={game.turn} open={pinned} />
          <QuickActions />
          <span className="mx-1 h-5 w-px bg-border" />
          <Tooltip>
            <TooltipTrigger asChild>
              <Button variant="ghost" size="icon" aria-label="Settings">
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

      <div className="flex min-h-0 flex-1 gap-3 p-3">
        <div className="flex min-h-0 min-w-0 flex-1 flex-col gap-2">
          <div className="table-grid relative min-h-0 flex-1 overflow-hidden rounded-xl border bg-card">
            <Button variant="ghost" className={`${menuLabel} absolute top-3 left-3`}>
              Battlefield
              <ChevronDown strokeWidth={1.5} className="text-muted-foreground" />
            </Button>
            {mine.zones.battlefield.map((c) => (
              <div key={c.id} className="absolute" style={{ left: c.x, top: c.y }}>
                <CardTile card={c} size="lg" free {...pick} selected={selected === c.id} />
              </div>
            ))}
            {/* The card under the pointer, large, in the corner away from the hand. */}
            {picked && <img src={cardImage(picked.image!)} alt={picked.name} className="absolute top-3 right-3 aspect-5/7 w-64 rounded-xl border object-cover" />}
          </div>
          <div className="flex flex-none flex-col gap-1 px-1">
            <Button variant="ghost" className={`${menuLabel} -ml-2 self-start`}>
              Hand
              <span className="font-normal text-muted-foreground tabular-nums">({mine.zones.hand.length})</span>
              <ChevronDown strokeWidth={1.5} className="text-muted-foreground" />
            </Button>
            <div className="flex min-h-34 gap-2 overflow-x-auto">
              {mine.zones.hand.map((c) => (
                <CardTile key={c.id} card={c} size="lg" {...pick} selected={selected === c.id} />
              ))}
            </div>
          </div>
        </div>

        {/* The piles never move: Command on top, then Library, Graveyard and Exile at the bottom. */}
        <aside className="flex flex-none flex-col justify-end gap-2 px-1">
          <Pile label="Command" cards={mine.zones.command} count={false} {...pick} />
          <Pile label="Library" cards={mine.zones.library} faceDown {...pick} />
          <Pile label="Graveyard" cards={mine.zones.graveyard} {...pick} />
          <Pile label="Exile" cards={mine.zones.exile} {...pick} />
        </aside>
      </div>
    </div>
  )
}
