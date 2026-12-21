import type { GameFacts, SavedGame } from "@/api/games"
import { cn } from "@/lib/utils"

/** What the app counted from one saved game (pcb/gamefacts.py): each seat's opening hand, land drops and plays, turn
 *  by turn. Facts only: the player played the game and judges it. Nothing here is counted in the browser. */
export function Facts({ game }: { game: SavedGame }) {
  const facts: GameFacts | undefined = game.facts
  if (!facts) return null
  if (!facts.counted)
    return (
      <section className="border-b p-4">
        <h3 className="text-sm font-medium">What the log shows</h3>
        <p className="mt-1 text-sm text-muted-foreground">This game was saved before the table kept notes that can be counted, so only its lines are here. Games you play from now on are counted.</p>
      </section>
    )
  return (
    <section className="border-b p-4">
      <h3 className="text-sm font-medium">What the log shows</h3>
      <p className="mt-1 text-xs text-muted-foreground">Counted from your moves at the table. The table knows no rules: a card put on the battlefield is a play, and an instant or sorcery that left your hand is one too.</p>
      <div className={cn("mt-3 grid gap-4", facts.seats.length > 1 && "xl:grid-cols-2")}>
        {facts.seats.map((seat) => (
          <div key={seat.id} className="rounded-lg border p-3">
            {facts.seats.length > 1 && <p className="mb-2 text-sm font-medium">{seat.deck}</p>}
            <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 text-sm">
              {seat.facts.map((f) => (
                <div key={f.label} className="contents">
                  <dt className="text-muted-foreground">{f.label}</dt>
                  <dd>{f.value}</dd>
                </div>
              ))}
            </dl>
            {seat.turns.length > 0 && (
              <table className="mt-3 w-full text-left text-sm">
                <thead className="text-xs text-muted-foreground">
                  <tr>
                    <th className="w-14 py-1 font-normal">Turn</th>
                    <th className="w-2/5 py-1 font-normal">Land from hand</th>
                    <th className="py-1 font-normal">Other cards played</th>
                  </tr>
                </thead>
                <tbody>
                  {seat.turns.map((t) => (
                    <tr key={t.turn} className="border-t align-top">
                      <td className="py-1.5 tabular-nums">{t.turn}</td>
                      <td className="py-1.5 pr-3">{t.lands.join(", ") || <span className="text-muted-foreground">None</span>}</td>
                      <td className="py-1.5">{t.plays.join(", ") || <span className="text-muted-foreground">None</span>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        ))}
      </div>
    </section>
  )
}
