import { Swords } from "lucide-react"
import { useEffect, useState } from "react"

import { gamesApi, type DeckFacts } from "@/api/games"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { sampleDecks } from "@/mocks/games"

import { useLogSync } from "./sync"

const when = (seconds: number) => new Date(seconds * 1000).toLocaleString(undefined, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" })
const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`

/** How often something came up, as a bar of the games it was watched in. No color says good or bad. */
function Counter({ label, n, of }: { label: string; n: number; of: number }) {
  return (
    <div>
      <div className="flex items-baseline justify-between gap-3 text-sm">
        <span>{label}</span>
        <span className="shrink-0 text-muted-foreground tabular-nums">
          {n} of {plural(of, "game")}
        </span>
      </div>
      <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-elevated" aria-hidden>
        <div className="h-full rounded-full bg-foreground/60" style={{ width: `${of ? (100 * n) / of : 0}%` }} />
      </div>
    </div>
  )
}

/** Game Logs > By deck: for each deck the player has played, how often each thing came up in its last ten games, as
 *  the app counted them (pcb/gamefacts.py). One unlucky game isn't a pattern, so the count across games is what
 *  shows. Facts only: no grade, no advice. The sample shows when the app can't be reached. */
export function ByDeck() {
  const sync = useLogSync()
  const [decks, setDecks] = useState<DeckFacts[] | null>(null)
  const [loaded, setLoaded] = useState(false)

  useEffect(() => {
    gamesApi
      .decks()
      .then((r) => setDecks(r.decks))
      .catch(() => setDecks(null))
      .finally(() => setLoaded(true))
  }, [sync.saved])

  if (!loaded) return <div className="flex-1" />
  const live = decks !== null
  const list = decks ?? sampleDecks
  return (
    <div className="flex flex-1 flex-col gap-4">
      {!live && (
        <Alert>
          <AlertTitle>This is a sample deck</AlertTitle>
          <AlertDescription>The One Shot app isn't answering, so your own games can't be counted. Start it with python3 app.py.</AlertDescription>
        </Alert>
      )}
      {list.length === 0 ? (
        <div className="flex flex-1 flex-col items-center justify-center gap-2 rounded-xl border border-dashed p-10 text-center">
          <p className="text-2xl font-semibold tracking-tight">Nothing to count yet</p>
          <p className="max-w-md text-sm text-muted-foreground">Play a deck at the playtest table and what its games show is counted here: mulligans, land drops and when the first cards came down.</p>
          <Button className="mt-4" onClick={() => (window.location.hash = "playtest")}>
            <Swords />
            Open the playtest table
          </Button>
        </div>
      ) : (
        <>
          <p className="max-w-2xl text-sm text-muted-foreground">How often each thing came up in a deck's last ten games. One unlucky game isn't a pattern, and what to do about any of it is your call.</p>
          <div className="grid items-start gap-4 lg:grid-cols-2">
            {list.map((deck) => (
              <section key={deck.deck} className="rounded-xl border bg-card p-4">
                <header className="flex items-baseline justify-between gap-3">
                  <h2 className="truncate text-base font-semibold tracking-tight">{deck.deck}</h2>
                  <span className="shrink-0 text-xs text-muted-foreground tabular-nums">{plural(deck.games, "game")}</span>
                </header>
                <div className="mt-4 space-y-4">
                  {deck.counters.map((c) => (
                    <Counter key={c.key} label={c.label} n={c.n} of={c.of} />
                  ))}
                  {deck.commander && (
                    <div className="flex items-baseline justify-between gap-3 text-sm">
                      <span>Commander first came down on turn</span>
                      <span className="text-muted-foreground tabular-nums">
                        {deck.commander.turns.join(", ")}
                        {deck.commander.turns.length < deck.commander.of && ` (${deck.commander.turns.length} of ${plural(deck.commander.of, "game")})`}
                      </span>
                    </div>
                  )}
                </div>
                <h3 className="mt-5 mb-1.5 text-xs font-medium text-muted-foreground">Game by game</h3>
                <ol className="space-y-1.5 text-sm">
                  {deck.last.map((g) => (
                    <li key={g.id} className="flex gap-3">
                      <span className="w-32 shrink-0 text-muted-foreground tabular-nums">{when(g.started)}</span>
                      <span>{g.flags.join(". ") || "None of these came up"}</span>
                    </li>
                  ))}
                </ol>
              </section>
            ))}
          </div>
        </>
      )}
    </div>
  )
}
