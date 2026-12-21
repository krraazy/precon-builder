import { useEffect, useState } from "react"

import { proxied } from "@/api/client"
import { deckApi, type FoundPrinting } from "@/api/deck"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { cardImage } from "@/lib/card-image"
import { cn } from "@/lib/utils"

import { useDeck } from "./deck-context"
import type { DeckCard } from "./view"

/** Every printing of one card, newest first: the player picks the art this deck shows, exports and plays with. */
export function ArtDialog({ card, onClose }: { card: DeckCard; onClose: () => void }) {
  const { id, busy, setPrinting } = useDeck()
  const [found, setFound] = useState<FoundPrinting[] | null>(null)
  const [error, setError] = useState("")

  useEffect(() => {
    if (!id) return
    let gone = false
    deckApi
      .printings(id, card.name)
      .then((answer) => !gone && setFound(answer.printings))
      .catch((e: unknown) => !gone && setError(e instanceof Error ? e.message : "Something went wrong."))
    return () => {
      gone = true
    }
  }, [id, card.name])

  const pick = (printing?: FoundPrinting) => void setPrinting(card.name, printing && { set: printing.set, number: printing.number }).then((ok) => ok && onClose())

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="sm:max-w-3xl">
        <DialogHeader>
          <DialogTitle>Pick the art for {card.name}</DialogTitle>
          <DialogDescription>Every printing, newest first. Your pick shows in this deck, on the playtest table and in the list you export.</DialogDescription>
        </DialogHeader>
        <div className="-mx-1 max-h-[60vh] overflow-y-auto px-1">
          {error && <p className="rounded-md bg-fail-surface px-3 py-2 text-sm text-fail">{error}</p>}
          {!found && !error && <p className="py-12 text-center text-sm text-muted-foreground">Looking up the printings…</p>}
          {found?.length === 0 && <p className="py-12 text-center text-sm text-muted-foreground">No other printings found for this card.</p>}
          {found && found.length > 0 && (
            <ul className="grid grid-cols-[repeat(auto-fill,minmax(132px,1fr))] gap-3 py-1">
              {found.map((printing) => {
                const label = `${printing.set} ${printing.number}`
                const current = card.printing === label
                return (
                  <li key={label}>
                    <button
                      type="button"
                      disabled={busy}
                      aria-pressed={current}
                      aria-label={`${printing.set_name}, ${label}`}
                      onClick={() => pick(printing)}
                      className={cn("block w-full overflow-hidden rounded-md border text-left outline-none focus-visible:ring-2 focus-visible:ring-ring", current ? "border-foreground" : "hover:border-input")}
                    >
                      <img src={cardImage(proxied(printing.image))} alt="" loading="lazy" className="block aspect-[5/7] w-full object-cover" />
                      <span className="block px-2 py-1.5">
                        <span className="block truncate text-xs font-medium">{printing.set_name}</span>
                        <span className="block truncate text-xs text-muted-foreground">
                          {label}
                          {printing.released && ` · ${printing.released}`}
                        </span>
                      </span>
                    </button>
                  </li>
                )
              })}
            </ul>
          )}
        </div>
        <DialogFooter>
          {card.printing && (
            <Button variant="ghost" className="mr-auto text-muted-foreground" disabled={busy} onClick={() => pick()}>
              Back to the usual art
            </Button>
          )}
          <Button variant="outline" onClick={onClose}>
            Close
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
