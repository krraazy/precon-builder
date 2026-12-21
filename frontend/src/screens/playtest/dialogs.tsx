import { useRef, useState } from "react"

import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Sheet, SheetContent, SheetDescription, SheetFooter, SheetHeader, SheetTitle } from "@/components/ui/sheet"

import { deckOf } from "./deal"
import { useTable } from "./store"

/** Asks for a number of cards, for drawing, moving or viewing several. */
export function AmountDialog({ title, label, most, onPick, onClose }: { title: string; label: string; most: number; onPick: (n: number) => void; onClose: () => void }) {
  const [n, setN] = useState("")
  const field = useRef<HTMLInputElement>(null)
  const amount = Math.min(most, Math.max(0, Math.floor(Number(n)) || 0))
  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent
        className="sm:max-w-md"
        // The menu that asked hands the focus back as it closes: the number field takes it.
        onOpenAutoFocus={(e) => {
          e.preventDefault()
          field.current?.focus()
        }}
      >
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
          <DialogDescription className="sr-only">At most {most}.</DialogDescription>
        </DialogHeader>
        <form
          className="flex flex-col gap-4"
          onSubmit={(e) => {
            e.preventDefault()
            if (!amount) return
            onClose()
            onPick(amount)
          }}
        >
          <div className="flex flex-col gap-2">
            <Label htmlFor="amount">{label}</Label>
            <Input id="amount" ref={field} autoFocus inputMode="numeric" value={n} onChange={(e) => setN(e.target.value.replace(/\D/g, ""))} className="h-10 tabular-nums" />
          </div>
          <DialogFooter>
            <Button type="submit" disabled={!amount}>
              Confirm
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}

const COMMON: [string, string][] = [
  ["Treasure", ""],
  ["Food", ""],
  ["Clue", ""],
  ["Soldier", "1/1"],
  ["Spirit", "1/1"],
  ["Zombie", "2/2"],
  ["Beast", "3/3"],
  ["Dragon", "5/5"],
]

/** Make a token: one of the usual ones, or any name with a power and toughness. */
export function TokenDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const token = useTable((s) => s.token)
  const [name, setName] = useState("")
  const [stats, setStats] = useState("")
  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Tokens</DialogTitle>
          <DialogDescription>Each click puts one on the battlefield. To copy a card, right-click it.</DialogDescription>
        </DialogHeader>
        <div className="grid grid-cols-2 gap-2">
          {COMMON.map(([n, s]) => (
            <Button key={n} variant="outline" className="justify-between" onClick={() => token(n, s)}>
              {n}
              <span className="text-muted-foreground tabular-nums">{s}</span>
            </Button>
          ))}
        </div>
        <form
          className="flex gap-2"
          onSubmit={(e) => {
            e.preventDefault()
            if (name.trim()) token(name.trim(), stats.trim())
          }}
        >
          <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="Any name" aria-label="Token name" className="h-10" />
          <Input value={stats} onChange={(e) => setStats(e.target.value)} placeholder="2/2" aria-label="Power and toughness" className="h-10 w-20" />
          <Button type="submit" disabled={!name.trim()}>
            Make
          </Button>
        </form>
      </DialogContent>
    </Dialog>
  )
}

/** Start the game over: asked first, since it clears the table. Restart deals the same decks again; Pick new decks
 *  opens the new game screen with them in their seats, to change or add to. */
export function RestartDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { restart, openSetup, game } = useTable()
  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>Start a new game?</DialogTitle>
          <DialogDescription>Restart shuffles every deck and draws seven, and Undo brings this game back. Pick new decks to set up a different table.</DialogDescription>
        </DialogHeader>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            Keep playing
          </Button>
          <Button
            variant="outline"
            onClick={() => {
              onClose()
              openSetup(game.seats.map(deckOf))
            }}
          >
            Pick new decks
          </Button>
          <Button
            onClick={() => {
              restart()
              onClose()
            }}
          >
            Restart
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

/** Everything that happened, turn by turn, oldest first. */
export function LogSheet({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { game, clearLog } = useTable()
  const [copied, setCopied] = useState(false)
  const many = game.seats.length > 1
  const who = (id: string) => game.seats.find((s) => s.id === id)?.commander ?? "A deck"
  const turns = [...new Set(game.log.map((e) => e.turn))]
  const text = turns.map((t) => [`Turn ${t}`, ...game.log.filter((e) => e.turn === t).map((e) => `  ${many ? `${who(e.seat)}: ` : ""}${e.text}`)].join("\n")).join("\n\n")
  return (
    <Sheet open={open} onOpenChange={(o) => !o && onClose()}>
      <SheetContent className="flex w-full flex-col gap-0 sm:max-w-md">
        <SheetHeader>
          <SheetTitle>Game log</SheetTitle>
          <SheetDescription>{game.log.length ? `${game.log.length} moves so far.` : "Nothing has happened yet."}</SheetDescription>
        </SheetHeader>
        <div className="flex-1 space-y-5 overflow-y-auto px-4 pb-4">
          {turns.map((t) => (
            <section key={t}>
              <h3 className="mb-1.5 text-xs font-medium text-muted-foreground">Turn {t}</h3>
              <ol className="space-y-1.5 text-sm">
                {game.log
                  .filter((e) => e.turn === t)
                  .map((e) => (
                    <li key={e.id}>
                      {many && <span className="text-muted-foreground">{who(e.seat)}: </span>}
                      {e.text}
                    </li>
                  ))}
              </ol>
            </section>
          ))}
        </div>
        <SheetFooter className="flex-row border-t">
          <Button variant="outline" className="flex-1" disabled={!game.log.length} onClick={clearLog}>
            Clear
          </Button>
          <Button
            className="flex-1"
            disabled={!game.log.length}
            onClick={() => {
              void navigator.clipboard.writeText(text).then(() => {
                setCopied(true)
                window.setTimeout(() => setCopied(false), 1500)
              })
            }}
          >
            {copied ? "Copied" : "Copy the log"}
          </Button>
        </SheetFooter>
      </SheetContent>
    </Sheet>
  )
}
