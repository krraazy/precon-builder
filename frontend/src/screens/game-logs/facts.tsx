import { ChevronDown } from "lucide-react"
import { useState } from "react"

import { gamesApi, type SavedGame, type SeatFacts } from "@/api/games"
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible"

import { Counter } from "./counter"

const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`

/** One seat's side of the review: what this game showed beside the audit's lines, then the plain facts. */
function Seat({ seat, many, live, onError }: { seat: SeatFacts; many: boolean; live: boolean; onError: (text: string) => void }) {
  const [pinned, setPinned] = useState<string[]>([])
  const review = seat.review ?? []
  return (
    <div className="space-y-3">
      {many && <p className="text-sm font-medium">{seat.deck}</p>}
      {review.length === 0 ? (
        <p className="rounded-lg border border-dashed p-3 text-sm text-muted-foreground">Nothing the counts watch came up in this game: no mulligan, a land every turn through the fourth, and a card besides lands by turn 3.</p>
      ) : (
        review.map((c) => {
          const state = pinned.includes(c.key) ? "done" : live && seat.saved ? "ready" : "off"
          const why = state === "done" ? "It's in this deck's side panel in the builder." : seat.saved ? "" : "Save a deck with this name in My Decks to pin notes to it."
          const go = () =>
            gamesApi
              .pin(seat.deck, c.key)
              .then(() => {
                setPinned((now) => [...now, c.key])
                onError("")
              })
              .catch((e: unknown) => onError(e instanceof Error ? e.message : "Something went wrong."))
          return <Counter key={c.key} label={c.label} n={c.n} of={c.of} check={c.check} pin={{ state, why, go }} swaps={live && seat.audit && c.check.length > 0 ? { deck: seat.deck, counter: c.key } : null} />
        })
      )}
      {review.length > 0 && (
        <p className="text-xs text-muted-foreground">
          Each bar counts this deck's last games, this one included. {seat.audit ? `The audit's numbers are from your audit of ${seat.audit.name} at Bracket ${seat.audit.bracket}.` : "Audit this deck and the audit's numbers show beside each count."}
        </p>
      )}
      <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 rounded-lg border p-3 text-sm">
        {seat.facts.map((f) => (
          <div key={f.label} className="contents">
            <dt className="text-muted-foreground">{f.label}</dt>
            <dd>{f.value}</dd>
          </div>
        ))}
      </dl>
    </div>
  )
}

/** The right side of a saved game: what the app counted from it (pcb/gamefacts.py), each thing beside the lines of
 *  the player's own audit, and under it, folded, the play checks: how the game was played, kept apart so a slip at the
 *  table isn't read as a flaw in the deck. Facts only; the player judges. Nothing here is counted in the browser. */
export function Review({ game, live, onError }: { game: SavedGame; live: boolean; onError: (text: string) => void }) {
  const facts = game.facts
  if (!facts) return null
  if (!facts.counted)
    return (
      <div>
        <h3 className="text-sm font-medium">What the log shows</h3>
        <p className="mt-1 text-sm text-muted-foreground">This game was saved before the table kept notes that can be counted, so only its lines are here. Games you play from now on are counted.</p>
      </div>
    )
  const many = facts.seats.length > 1
  const checks = facts.seats.flatMap((seat) => seat.checks.map((c) => ({ ...c, deck: seat.deck })))
  return (
    <div className="space-y-5">
      <div>
        <h3 className="text-sm font-medium">What the log shows</h3>
        <p className="mt-1 text-xs text-muted-foreground">Counted from your moves at the table, which knows no rules: a card put on the battlefield is a play, and so is an instant or sorcery that left your hand.</p>
      </div>
      {facts.seats.map((seat) => (
        <Seat key={seat.id} seat={seat} many={many} live={live} onError={onError} />
      ))}
      <Collapsible className="rounded-lg border">
        <CollapsibleTrigger className="group flex min-h-11 w-full items-center justify-between gap-3 px-3 text-left text-sm">
          <span>
            Play checks <span className="text-muted-foreground tabular-nums">· {checks.length ? plural(checks.length, "thing") + " to look at" : "nothing to look at"}</span>
          </span>
          <ChevronDown className="size-4 text-muted-foreground transition-transform group-data-[state=open]:rotate-180" />
        </CollapsibleTrigger>
        <CollapsibleContent className="space-y-2 border-t p-3 text-sm">
          <p className="text-xs text-muted-foreground">These are about how the game was played, not about the deck, and they never count toward a deck's numbers. A card can make any of them right. Missed triggers can't be seen by counting.</p>
          {checks.length === 0 ? (
            <p className="text-muted-foreground">Nothing stood out.</p>
          ) : (
            <ul className="space-y-1.5">
              {checks.map((c, i) => (
                <li key={i} className="flex gap-3">
                  <span className="w-14 shrink-0 text-muted-foreground tabular-nums">Turn {c.turn}</span>
                  <span>
                    {many && <span className="text-muted-foreground">{c.deck}: </span>}
                    {c.text}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </CollapsibleContent>
      </Collapsible>
    </div>
  )
}
