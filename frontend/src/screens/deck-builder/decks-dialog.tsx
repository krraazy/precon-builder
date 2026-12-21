import { Check } from "lucide-react"
import { useState } from "react"

import { deckApi } from "@/api/deck"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"

import { CardSearch } from "./card-search"
import { useDeck } from "./deck-context"

/** Start a deck (empty, around a commander, or from a pasted list), or import a list. Either way it is a new deck in
 *  My Decks, next to the ones the player has: nothing is replaced. Then the new deck opens. */
export function DecksDialog() {
  const { asking, ask, create, busy, error, clearError } = useDeck()
  const [name, setName] = useState("")
  const [commander, setCommander] = useState("")
  const [text, setText] = useState("")
  const importing = asking === "import"

  const close = (next: boolean) => {
    if (next) return
    clearError()
    ask(null)
  }
  const done = (ok: boolean) => {
    if (!ok) return
    setName("")
    setCommander("")
    setText("")
    ask(null)
    window.location.hash = "deck"
  }

  const nameField = (
    <div className="flex flex-col gap-2">
      <Label htmlFor="deck-name">Name</Label>
      <Input
        id="deck-name"
        value={name}
        onChange={(e) => setName(e.target.value)}
        placeholder={importing ? "The list's own name, or the commander's" : "Untitled deck"}
        autoComplete="off"
        className="h-10"
      />
    </div>
  )
  const commanderField = (
    <div className="flex flex-col gap-2">
      <Label>{importing ? "Commander, if the list doesn't name it" : "Commander"}</Label>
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
        <CardSearch find={deckApi.commanders} onPick={(card) => setCommander(card.name)} placeholder={importing ? "Search for one" : "Pick one now or later"} />
      )}
    </div>
  )
  const listField = (
    <div className="flex flex-col gap-2">
      <Label htmlFor="deck-list">{importing ? "Decklist" : "Paste a list to start from"}</Label>
      <Textarea
        id="deck-list"
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder={
          importing ? "Commander\n1 Anowon, the Ruin Thief\n\nDeck\n1 Sol Ring\n1 Arcane Signet\n..." : "Leave empty to start from scratch.\n\n1 Sol Ring\n1 Arcane Signet\n..."
        }
        className={importing ? "h-48 font-mono text-sm" : "h-32 font-mono text-sm"}
      />
      <p className="text-xs text-muted-foreground">Text from Moxfield, Archidekt or any other site works, and so does an Archidekt link.</p>
    </div>
  )

  return (
    <Dialog open={asking !== null} onOpenChange={close}>
      <DialogContent className="sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>{importing ? "Import a deck" : "New deck"}</DialogTitle>
          <DialogDescription>
            {importing
              ? "It's saved as a new deck in My Decks, next to the ones you have. Every change you make after is saved as you go."
              : "It's saved in My Decks, next to the ones you have. Every change you make is saved as you go."}
          </DialogDescription>
        </DialogHeader>
        <form
          className="flex flex-col gap-4"
          onSubmit={(event) => {
            event.preventDefault()
            void create({ name: name.trim() || undefined, commander: commander || undefined, text: text.trim() || undefined }).then(done)
          }}
        >
          {importing && listField}
          <div className="grid gap-4 sm:grid-cols-2">
            {nameField}
            {commanderField}
          </div>
          {!importing && listField}
          {error && (
            <Alert className="border-transparent bg-fail-surface">
              <AlertDescription className="text-fail">{error}</AlertDescription>
            </Alert>
          )}
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => close(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={busy || (importing && !text.trim())}>
              {importing ? (busy ? "Importing..." : "Import the deck") : busy ? "Starting..." : "Start the deck"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
