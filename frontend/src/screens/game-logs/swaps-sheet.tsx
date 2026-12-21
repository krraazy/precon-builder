import { useEffect, useState } from "react"

import { gamesApi, type Swaps } from "@/api/games"
import { SwapIdea } from "@/components/swap-idea"
import { Button } from "@/components/ui/button"
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from "@/components/ui/sheet"
import { Skeleton } from "@/components/ui/skeleton"
import { useAudit } from "@/screens/audit/audit-context"

/** Request swaps: the player asked, so the app looks for swaps for the lines of their own audit that speak to one
 *  count. Ideas only: a swap is made in the audit, by the player. */
export function SwapsSheet({ deck, counter, label, onClose }: { deck: string; counter: string; label: string; onClose: () => void }) {
  const { open, busy } = useAudit()
  const [found, setFound] = useState<{ swaps: Swaps | null; error: string } | null>(null)

  useEffect(() => {
    let on = true
    gamesApi
      .swaps(deck, counter)
      .then((swaps) => on && setFound({ swaps, error: "" }))
      .catch((e: Error) => on && setFound({ swaps: null, error: e.message }))
    return () => {
      on = false
    }
  }, [deck, counter])

  const swaps = found?.swaps
  const any = swaps?.lines.some((line) => line.ideas.length > 0)
  const toAudit = () => {
    if (!swaps) return
    void open(swaps.audit.id).then((ok) => {
      if (!ok) return
      onClose()
      window.location.hash = "audit"
    })
  }
  return (
    <Sheet open onOpenChange={(now) => !now && onClose()}>
      <SheetContent className="w-full gap-0 sm:max-w-xl">
        <SheetHeader className="border-b">
          <SheetTitle>Swap ideas for {deck}</SheetTitle>
          <SheetDescription>{label}. Ideas for the numbers of your own audit that speak to it.</SheetDescription>
        </SheetHeader>
        <div className="flex-1 space-y-6 overflow-y-auto p-4">
          {!found ? (
            <div className="flex flex-col gap-3" aria-label="Looking for swaps">
              {[0, 1, 2].map((n) => (
                <Skeleton key={n} className="h-48 rounded-xl" />
              ))}
              <p className="text-sm text-muted-foreground">Looking for swaps. The first look at a commander takes up to a minute.</p>
            </div>
          ) : !swaps ? (
            <p className="rounded-md bg-fail-surface px-3 py-2 text-sm text-fail">{found.error}</p>
          ) : (
            <>
              {swaps.lines.map((line) => (
                <section key={line.key}>
                  <div className="flex items-baseline justify-between gap-3 text-sm">
                    <h3 className="font-medium">{line.label}</h3>
                    <span className="text-right text-muted-foreground tabular-nums">
                      {line.value} · the audit aims for {line.aim}
                    </span>
                  </div>
                  {!line.off ? (
                    <p className="mt-2 text-sm text-muted-foreground">Your audit has this number where it aims, so there is nothing to swap for it.</p>
                  ) : line.ideas.length === 0 ? (
                    <p className="mt-2 text-sm text-muted-foreground">No swap helps this number without making another one worse.</p>
                  ) : (
                    <ul className="mt-3 flex flex-col gap-3">
                      {line.ideas.map((idea) => (
                        <SwapIdea key={`${idea.cut}-${idea.add}`} idea={idea} />
                      ))}
                    </ul>
                  )}
                </section>
              ))}
              <p className="text-xs text-muted-foreground">
                Cards come from what {swaps.audit.name}'s players run on EDHREC and the most played cards in its colors. The app tried each swap on your audited list and kept the ones that move the number. No AI picks or ranks them, and nothing changes until you make a swap in the audit.
              </p>
              {any && (
                <Button variant="outline" className="h-10 w-full" disabled={busy} onClick={toAudit}>
                  Open this audit to make a swap
                </Button>
              )}
            </>
          )}
        </div>
      </SheetContent>
    </Sheet>
  )
}
