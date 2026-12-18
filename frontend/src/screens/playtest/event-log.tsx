import { Copy } from "lucide-react"

import { Button } from "@/components/ui/button"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"

import type { Game } from "./types"

const Stat = ({ label, value }: { label: string; value: number }) => (
  <div className="flex flex-1 flex-col gap-0.5">
    <span className="text-xs font-medium text-muted-foreground">{label}</span>
    <span className="text-lg font-semibold tracking-tight tabular-nums">{value}</span>
  </div>
)

/** Everything that happened, newest at the bottom, grouped by turn, under a few running numbers for this seat. */
export function EventLog({ game, stats }: { game: Game; stats: { drawn: number; played: number; power: number } }) {
  const names = Object.fromEntries(game.seats.map((s) => [s.id, s.player]))
  const turns = [...new Set(game.log.map((e) => e.turn))]
  return (
    <section className="flex min-h-0 flex-1 flex-col rounded-xl border bg-card">
      <header className="flex h-12 flex-none items-center justify-between border-b pr-1 pl-4">
        <h2 className="text-sm font-medium">Game log</h2>
        <Tooltip>
          <TooltipTrigger asChild>
            <Button variant="ghost" size="icon" aria-label="Copy the log as text">
              <Copy strokeWidth={1.5} />
            </Button>
          </TooltipTrigger>
          <TooltipContent>Copy the log as text</TooltipContent>
        </Tooltip>
      </header>
      <div className="flex flex-none gap-3 border-b px-4 py-3">
        <Stat label="Drawn" value={stats.drawn} />
        <Stat label="Played" value={stats.played} />
        <Stat label="Power" value={stats.power} />
      </div>
      <ScrollArea className="min-h-0 flex-1">
        <div className="flex flex-col gap-4 p-4">
          {turns.map((turn) => (
            <div key={turn} className="flex flex-col gap-2">
              <h3 className="text-xs font-medium text-muted-foreground tabular-nums">Turn {turn}</h3>
              <ol className="flex flex-col gap-2">
                {game.log
                  .filter((e) => e.turn === turn)
                  .map((e) => (
                    <li key={e.id} className="flex gap-3 text-sm">
                      <span className="w-12 flex-none text-muted-foreground">{names[e.seat]}</span>
                      <span>{e.text}</span>
                    </li>
                  ))}
              </ol>
            </div>
          ))}
        </div>
      </ScrollArea>
    </section>
  )
}
