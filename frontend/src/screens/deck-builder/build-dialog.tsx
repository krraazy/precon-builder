import { useEffect, useState } from "react"

import { Check } from "lucide-react"

import { deckApi, type RawCardSummary, type SavedDeck } from "@/api/deck"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"

import { useDeck } from "./deck-context"
import { manaText } from "./format"

const BRACKETS = [
  [1, "Exhibition"],
  [2, "Core, like a Wizards precon"],
  [3, "Upgraded"],
  [4, "Optimized"],
] as const
const LEVELS = ["Safe precon", "Tuned", "Creative", "Wild brew"]

/** Pick a commander and build a deck for it, or reopen a saved deck. */
export function BuildDialog() {
  const { asking, ask, build, open, busy, error, clearError } = useDeck()
  const [query, setQuery] = useState("")
  const [found, setFound] = useState<RawCardSummary[]>([])
  const [commander, setCommander] = useState("")
  const [bracket, setBracket] = useState(2)
  const [creativity, setCreativity] = useState(2)
  const [saved, setSaved] = useState<SavedDeck[]>([])

  useEffect(() => {
    if (!asking) return
    let on = true
    deckApi
      .saved()
      .then((got) => on && setSaved(got.groups.flatMap((g) => g.revisions).sort((a, b) => b.created - a.created)))
      .catch(() => on && setSaved([]))
    return () => {
      on = false
    }
  }, [asking])

  useEffect(() => {
    if (query.trim().length < 2 || query === commander) return
    let on = true
    const timer = window.setTimeout(() => {
      deckApi
        .search(query)
        .then((got) => on && setFound(got.results.slice(0, 6)))
        .catch(() => on && setFound([]))
    }, 200)
    return () => {
      on = false
      window.clearTimeout(timer)
    }
  }, [query, commander])

  const close = (next: boolean) => {
    if (!next) clearError()
    ask(next)
  }
  const done = (ok: boolean) => {
    if (!ok) return
    setQuery("")
    setCommander("")
    setFound([])
    ask(false)
    window.location.hash = "decks"
  }
  const results = query === commander || query.trim().length < 2 ? [] : found

  return (
    <Dialog open={asking} onOpenChange={close}>
      <DialogContent className="sm:max-w-xl">
        <DialogHeader>
          <DialogTitle>Build a deck</DialogTitle>
          <DialogDescription>Pick a legendary creature. The builder makes a 100-card deck around it in a minute or two.</DialogDescription>
        </DialogHeader>
        <form
          className="flex flex-col gap-4"
          onSubmit={(event) => {
            event.preventDefault()
            void build({ commander, bracket, creativity }).then(done)
          }}
        >
          <div className="flex flex-col gap-2">
            <Label htmlFor="build-commander">Commander</Label>
            <Input
              id="build-commander"
              value={query}
              onChange={(e) => {
                setQuery(e.target.value)
                setCommander("")
              }}
              placeholder="Start typing a name"
              autoComplete="off"
              className="h-10"
            />
            {results.length > 0 && (
              <ul className="flex flex-col gap-1 rounded-md border p-1">
                {results.map((card) => (
                  <li key={card.name}>
                    <Button
                      type="button"
                      variant="ghost"
                      className="w-full justify-between font-normal"
                      onClick={() => {
                        setCommander(card.name)
                        setQuery(card.name)
                      }}
                    >
                      <span className="truncate">{card.name}</span>
                      <span className="text-xs text-muted-foreground">{manaText(card.mana_cost)}</span>
                    </Button>
                  </li>
                ))}
              </ul>
            )}
            {commander && (
              <p className="flex items-center gap-2 text-sm text-muted-foreground">
                <Check className="size-4" />
                {commander}
              </p>
            )}
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="flex flex-col gap-2">
              <Label htmlFor="build-bracket">How strong is your table?</Label>
              <Select value={String(bracket)} onValueChange={(v) => setBracket(Number(v))}>
                <SelectTrigger id="build-bracket" className="h-10 w-full">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {BRACKETS.map(([n, name]) => (
                    <SelectItem key={n} value={String(n)}>
                      Bracket {n}, {name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="flex flex-col gap-2">
              <Label htmlFor="build-level">How adventurous?</Label>
              <Select value={String(creativity)} onValueChange={(v) => setCreativity(Number(v))}>
                <SelectTrigger id="build-level" className="h-10 w-full">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {LEVELS.map((name, n) => (
                    <SelectItem key={name} value={String(n)}>
                      {name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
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
            <Button type="submit" disabled={busy || !commander}>
              {busy ? "Building..." : "Build the deck"}
            </Button>
          </DialogFooter>
        </form>
        {saved.length > 0 && (
          <div className="border-t pt-4">
            <p className="text-sm font-medium">Saved decks</p>
            <ul className="mt-2 flex max-h-40 flex-col gap-1 overflow-y-auto">
              {saved.map((item) => (
                <li key={item.rev_id}>
                  <Button variant="ghost" className="w-full justify-between font-normal" disabled={busy} onClick={() => void open(item.rev_id).then(done)}>
                    <span className="truncate">{item.name}</span>
                    <span className="text-xs text-muted-foreground">
                      Bracket {item.bracket} · {new Date(item.created * 1000).toLocaleDateString()}
                    </span>
                  </Button>
                </li>
              ))}
            </ul>
          </div>
        )}
      </DialogContent>
    </Dialog>
  )
}
