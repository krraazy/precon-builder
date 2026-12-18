import { ChevronDown, Download, Minus, PanelRight, Plus, RotateCcw, Settings } from "lucide-react"
import { useState } from "react"

import { Button } from "@/components/ui/button"
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "@/components/ui/dropdown-menu"
import { Input } from "@/components/ui/input"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { cardImage } from "@/lib/card-image"
import { game as sample } from "@/mocks/game"

import { EventLog } from "./event-log"
import { Battlefield, Dock } from "./seats"
import { Toolbar } from "./toolbar"
import { PHASES, type TableCard, type ZoneName } from "./types"

const ZONE_WORDS: Record<ZoneName, string> = { library: "library", hand: "hand", battlefield: "battlefield", graveyard: "graveyard", exile: "exile", command: "command zone" }

/** The playtest table, static for now (step 1). One seat fills the screen: its counters and the phases on top, the
 *  free battlefield with the floating toolbar, the hand and piles in the dock, the picked card and the log on the
 *  right. Up to four seats share the table; the row of seats switches between them. Switching seats, picking a card
 *  and hiding the log work; every game action arrives in step 2. */
export function Playtest() {
  const [game, setGame] = useState(sample)
  const [selected, setSelected] = useState<string | null>(() => sample.seats[0].zones.hand[2]?.id ?? null)
  const [log, setLog] = useState(true)
  const mine = game.seats.find((s) => s.id === game.viewing) ?? game.seats[0]
  const pick = { selected, onSelect: (card: TableCard) => setSelected(card.id) }

  // Where the picked card is, for the panel on the right.
  let picked: { card: TableCard; where: string } | null = null
  for (const seat of game.seats)
    for (const zone of Object.keys(seat.zones) as ZoneName[]) {
      const card = seat.zones[zone].find((c) => c.id === selected)
      if (card && !card.faceDown && card.image) picked = { card, where: `${seat.player}, ${ZONE_WORDS[zone]}` }
    }

  const counters: [string, number][] = [
    ["Poison", mine.poison],
    ["Energy", mine.energy],
    ["Experience", mine.experience],
    ["Commander tax", mine.casts * 2],
    ["Storm count", mine.storm],
    ...game.seats.filter((s) => s.id !== mine.id).map((s): [string, number] => [`Commander damage from ${s.player}`, mine.commanderDamage[s.id] ?? 0]),
  ]

  return (
    <div className="flex min-h-0 min-w-0 flex-1 flex-col gap-3">
      {/* Who is at the table. */}
      <div className="flex flex-none items-center gap-2">
        <div className="flex min-w-0 gap-1" role="group" aria-label="Seats">
          {game.seats.map((seat) => (
            <Button key={seat.id} variant={seat.id === mine.id ? "secondary" : "ghost"} aria-pressed={seat.id === mine.id} onClick={() => setGame({ ...game, viewing: seat.id })} className="min-w-0 gap-2 px-3">
              {game.active === seat.id && <span className="size-2 flex-none rounded-full bg-foreground" aria-label="Their turn" />}
              <span className={seat.id === mine.id ? "truncate font-medium" : "truncate font-normal text-muted-foreground"}>{seat.commander.split(",")[0]}</span>
              <span className="font-medium tabular-nums">{seat.life}</span>
            </Button>
          ))}
          <Button variant="ghost" disabled={game.seats.length >= 4} className="px-3 font-normal text-muted-foreground">
            <Plus strokeWidth={1.5} />
            Add a deck
          </Button>
        </div>
        <div className="ml-auto flex flex-none items-center gap-2">
          <Button variant="outline">
            <Download strokeWidth={1.5} />
            Change deck
          </Button>
          {(
            [
              ["Table settings", Settings],
              ["Reset the game", RotateCcw],
            ] as const
          ).map(([label, Icon]) => (
            <Tooltip key={label}>
              <TooltipTrigger asChild>
                <Button variant="outline" size="icon" aria-label={label}>
                  <Icon strokeWidth={1.5} />
                </Button>
              </TooltipTrigger>
              <TooltipContent>{label}</TooltipContent>
            </Tooltip>
          ))}
          <Tooltip>
            <TooltipTrigger asChild>
              <Button variant={log ? "secondary" : "outline"} size="icon" aria-label="Game log" aria-pressed={log} onClick={() => setLog(!log)}>
                <PanelRight strokeWidth={1.5} />
              </Button>
            </TooltipTrigger>
            <TooltipContent>Game log</TooltipContent>
          </Tooltip>
        </div>
      </div>

      {/* This seat's numbers, the turn and the phases. */}
      <div className="flex flex-none items-center gap-3">
        <div className="flex items-center gap-1" role="group" aria-label="Life">
          {[-5, -1].map((n) => (
            <Button key={n} variant="outline" className="w-10 px-0 tabular-nums" aria-label={`Life ${n}`}>
              {n === -1 ? <Minus strokeWidth={1.5} /> : n}
            </Button>
          ))}
          <Input defaultValue={mine.life} key={mine.id} aria-label="Life total" inputMode="numeric" className="w-14 px-0 text-center text-lg font-semibold tracking-tight tabular-nums" />
          {[1, 5].map((n) => (
            <Button key={n} variant="outline" className="w-10 px-0 tabular-nums" aria-label={`Life +${n}`}>
              {n === 1 ? <Plus strokeWidth={1.5} /> : `+${n}`}
            </Button>
          ))}
        </div>
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="outline">
              Counters
              <ChevronDown strokeWidth={1.5} className="text-muted-foreground" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="start" className="w-72">
            {counters.map(([label, value]) => (
              <DropdownMenuItem key={label} className="justify-between">
                {label}
                <span className="font-medium tabular-nums">{value}</span>
              </DropdownMenuItem>
            ))}
          </DropdownMenuContent>
        </DropdownMenu>
        <span className="text-lg font-semibold tracking-tight whitespace-nowrap tabular-nums">Turn {game.turn}</span>
        <div className="ml-auto flex gap-1" role="group" aria-label="Phase">
          {PHASES.map((phase) => (
            <Button key={phase} variant={phase === game.phase ? "secondary" : "ghost"} aria-pressed={phase === game.phase} className={phase === game.phase ? "px-3 font-medium" : "px-3 font-normal text-muted-foreground"}>
              {phase}
            </Button>
          ))}
        </div>
      </div>

      <div className="flex min-h-0 flex-1 gap-4">
        <div className="flex min-h-0 min-w-0 flex-1 flex-col gap-3">
          <div className="relative flex min-h-0 flex-1">
            <Battlefield seat={mine} {...pick} />
            <Toolbar turn={game.turn} />
          </div>
          <Dock seat={mine} {...pick} />
        </div>

        {log && (
          <aside className="flex min-h-0 w-72 flex-none flex-col gap-3">
            <section className="flex flex-none flex-col gap-3 rounded-xl border bg-card p-4">
              {picked ? (
                <>
                  <img src={cardImage(picked.card.image!)} alt="" className="mx-auto aspect-5/7 w-52 rounded-xl border object-cover" />
                  <p className="text-xs text-muted-foreground">
                    {picked.where}
                    {picked.card.tapped && ", tapped"}
                    {picked.card.counters?.map((c) => `, ${c.label} ×${c.n}`)}
                  </p>
                </>
              ) : (
                <p className="flex h-44 items-center justify-center text-sm text-muted-foreground">Point at a card to see it here.</p>
              )}
            </section>
            <EventLog game={game} stats={{ drawn: 12, played: 13, power: mine.zones.battlefield.length ? 7 : 0 }} />
          </aside>
        )}
      </div>
    </div>
  )
}
