import { Check, Trash2 } from "lucide-react"
import { useEffect, useState } from "react"

import { deckApi, type DeckSummary } from "@/api/deck"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"

import { CardSearch } from "./card-search"
import { useDeck } from "./deck-context"

/** Start a deck (empty, around a commander, or from a pasted list) or open one of your own. */
export function DecksDialog() {
  const { asking, ask, create, open, close: closeDeck, deck, live, busy, error, clearError } = useDeck()
  const [name, setName] = useState("")
  const [commander, setCommander] = useState("")
  const [text, setText] = useState("")
  const [saved, setSaved] = useState<DeckSummary[]>([])
  const [doomed, setDoomed] = useState<string | null>(null)

  useEffect(() => {
    if (!asking) return
    let on = true
    deckApi
      .list()
      .then((got) => on && setSaved(got.decks))
      .catch(() => on && setSaved([]))
    return () => {
      on = false
    }
  }, [asking])

  const close = (next: boolean) => {
    if (!next) clearError()
    setDoomed(null)
    ask(next)
  }
  const done = (ok: boolean) => {
    if (!ok) return
    setName("")
    setCommander("")
    setText("")
    ask(false)
    window.location.hash = "decks"
  }
  const remove = async (id: string) => {
    try {
      setSaved((await deckApi.remove(id)).decks)
      if (live && deck.id === id) closeDeck()
    } catch {
      // The list stays as it was; the next open says what is wrong.
    }
    setDoomed(null)
  }

  return (
    <Dialog open={asking} onOpenChange={close}>
      <DialogContent className="sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>Your decks</DialogTitle>
          <DialogDescription>Start a new deck, or open one you have. Every change you make is saved as you go.</DialogDescription>
        </DialogHeader>
        <form
          className="flex flex-col gap-4"
          onSubmit={(event) => {
            event.preventDefault()
            void create({ name: name.trim() || undefined, commander: commander || undefined, text: text.trim() || undefined }).then(done)
          }}
        >
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="flex flex-col gap-2">
              <Label htmlFor="deck-name">Name</Label>
              <Input id="deck-name" value={name} onChange={(e) => setName(e.target.value)} placeholder="Untitled deck" autoComplete="off" className="h-10" />
            </div>
            <div className="flex flex-col gap-2">
              <Label>Commander</Label>
              {commander ? (
                <div className="flex h-10 items-center justify-between gap-2 rounded-md border px-3 text-sm">
                  <span className="flex min-w-0 items-center gap-2">
                    <Check className="size-4 shrink-0 text-muted-foreground" />
                    <span className="truncate">{commander}</span>
                  </span>
                  <Button type="button" variant="ghost" className="-mr-3" onClick={() => setCommander("")}>
                    Change
                  </Button>
                </div>
              ) : (
                <CardSearch find={deckApi.commanders} onPick={(card) => setCommander(card.name)} placeholder="Pick one now or later" />
              )}
            </div>
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="deck-list">Paste a list to start from</Label>
            <Textarea
              id="deck-list"
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder={"Leave empty to start from scratch.\n\n1 Sol Ring\n1 Arcane Signet\n..."}
              className="h-32 font-mono text-sm"
            />
            <p className="text-xs text-muted-foreground">Text from Moxfield, Archidekt or any other site works, and so does an Archidekt link.</p>
          </div>
          {error && (
            <Alert className="border-transparent bg-fail-surface">
              <AlertDescription className="text-fail">{error}</AlertDescription>
            </Alert>
          )}
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => close(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={busy}>
              {busy ? "Starting..." : "Start the deck"}
            </Button>
          </DialogFooter>
        </form>
        {saved.length > 0 && (
          <div className="border-t pt-4">
            <p className="text-sm font-medium">Open a deck</p>
            <ul className="mt-2 flex max-h-56 flex-col gap-1 overflow-y-auto">
              {saved.map((item) => (
                <li key={item.id} className="flex items-center gap-1">
                  {doomed === item.id ? (
                    <>
                      <span className="min-w-0 flex-1 truncate px-3 text-sm">Delete {item.name} for good?</span>
                      <Button variant="outline" onClick={() => setDoomed(null)}>
                        Keep it
                      </Button>
                      <Button variant="outline" className="text-fail" onClick={() => void remove(item.id)}>
                        Delete
                      </Button>
                    </>
                  ) : (
                    <>
                      <Button variant="ghost" className="min-w-0 flex-1 justify-between gap-3 font-normal" disabled={busy} onClick={() => void open(item.id).then(done)}>
                        <span className="min-w-0 truncate text-left">
                          {item.name}
                          {item.commanders.length > 0 && item.commanders[0] !== item.name && <span className="ml-2 text-muted-foreground">{item.commanders.join(" and ")}</span>}
                        </span>
                        <span className="shrink-0 text-xs text-muted-foreground">
                          {item.cards} cards · {new Date(item.updated * 1000).toLocaleDateString()}
                        </span>
                      </Button>
                      <Button variant="ghost" size="icon" aria-label={`Delete ${item.name}`} className="size-10 text-muted-foreground" onClick={() => setDoomed(item.id)}>
                        <Trash2 />
                      </Button>
                    </>
                  )}
                </li>
              ))}
            </ul>
          </div>
        )}
      </DialogContent>
    </Dialog>
  )
}
