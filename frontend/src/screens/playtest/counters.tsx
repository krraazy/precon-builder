import { BookmarkMinus, BookmarkPlus, Clock, Crown, Feather, Gem, Heart, Shield, ShieldCheck, Skull, Swords, Zap, type LucideIcon } from "lucide-react"
import { useState } from "react"

import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"

import { Stepper } from "./stepper"
import { useTable } from "./store"
import type { TableCard } from "./types"

type Counter = { label: string; n: number }

/** The counters the dialog offers by name. The player can type any other name. */
const KINDS = ["+1/+1", "-1/-1", "Charge", "Time", "Deathtouch", "Double strike", "First strike", "Flying", "Hexproof", "Indestructible", "Lifelink", "Menace", "Reach", "Trample", "Vigilance", "Loyalty", "Lore", "Shield", "Stun", "Oil", "Finality", "Quest", "Level", "Age", "Fade", "Verse", "Page", "Keyword"]

const ICONS: Record<string, LucideIcon> = {
  "+1/+1": BookmarkPlus,
  "-1/-1": BookmarkMinus,
  Charge: Zap,
  Time: Clock,
  Deathtouch: Skull,
  "Double strike": Swords,
  Flying: Feather,
  Hexproof: ShieldCheck,
  Indestructible: Gem,
  Lifelink: Heart,
  Loyalty: Crown,
  Shield: Shield,
}

/** A counter's mark: its icon, or the first letters of a name that has none. */
function Mark({ label }: { label: string }) {
  const Icon = ICONS[label]
  return Icon ? <Icon strokeWidth={1.5} className="size-4" /> : <span className="text-[0.625rem] leading-none font-semibold">{label.slice(0, 2)}</span>
}

/** The counters on a battlefield card, as marks beside its top right corner: one per kind, with how many when there
 *  is more than one, and the name on hover. A click puts one more on; a right-click takes one off. */
export function CounterBadges({ card }: { card: TableCard }) {
  const counter = useTable((t) => t.counter)
  if (!card.counters?.length) return null
  return (
    <span className="absolute top-0 left-full z-10 ml-1 flex flex-col gap-1.5">
      {card.counters.map((c) => (
        <Tooltip key={c.label}>
          <TooltipTrigger asChild>
            <Button
              variant="outline"
              size="icon"
              aria-label={`${c.n} ${c.label} on ${card.name}: click for one more, right-click for one fewer`}
              // Pressed, never dragged, and its right-click is its own.
              onPointerDown={(e) => e.stopPropagation()}
              onDoubleClick={(e) => e.stopPropagation()}
              onClick={() => counter(card.id, c.label, 1)}
              onContextMenu={(e) => {
                e.preventDefault()
                e.stopPropagation()
                counter(card.id, c.label, -1)
              }}
              className="relative size-7 rounded-md border-input !bg-card hover:!bg-elevated"
            >
              <Mark label={c.label} />
              {c.n > 1 && <span className="absolute -top-1.5 -right-1.5 flex h-4 min-w-4 items-center justify-center rounded-sm bg-foreground px-0.5 text-[0.625rem] leading-none font-semibold text-background tabular-nums">{c.n}</span>}
            </Button>
          </TooltipTrigger>
          <TooltipContent side="right">{c.label}</TooltipContent>
        </Tooltip>
      ))}
    </span>
  )
}

/** The counters on a card (or on every highlighted card), edited as a list and put on with one press: search the
 *  known kinds or type any name of the player's own. `fresh` opens it ready to name a new counter. */
export function CountersDialog({ cards, fresh, onClose }: { cards: TableCard[]; fresh?: boolean; onClose: () => void }) {
  const setCounters = useTable((t) => t.setCounters)
  const [draft, setDraft] = useState<Counter[]>(() => (cards[0]?.counters ?? []).map((c) => ({ ...c })))
  const [q, setQ] = useState("")
  const typed = q.trim()
  const has = (label: string) => draft.some((c) => c.label.toLowerCase() === label.toLowerCase())
  const found = KINDS.filter((k) => !has(k) && k.toLowerCase().includes(typed.toLowerCase()))
  const own = !!typed && !has(typed) && !KINDS.some((k) => k.toLowerCase() === typed.toLowerCase())
  const add = (label: string) => {
    setDraft([...draft, { label, n: 1 }])
    setQ("")
  }
  const step = (label: string, by: number) => setDraft(draft.map((c) => (c.label === label ? { ...c, n: Math.max(0, c.n + by) } : c)))
  const apply = () => {
    setCounters(cards.map((c) => c.id), draft.filter((c) => c.n > 0))
    onClose()
  }
  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="flex max-h-[85svh] flex-col sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Custom Counters</DialogTitle>
          <DialogDescription>{cards.length > 1 ? `On the ${cards.length} highlighted cards.` : `On ${cards[0]?.faceDown ? "this card" : cards[0]?.name}.`}</DialogDescription>
        </DialogHeader>
        <div className="flex min-h-0 flex-col gap-2">
          <Label htmlFor="counter-search">{fresh ? "New counter" : "Ability Counters"}</Label>
          <Input
            id="counter-search"
            autoFocus
            value={q}
            placeholder={fresh ? "Name the counter..." : "Search ability counters..."}
            onChange={(e) => setQ(e.target.value)}
            onKeyDown={(e) => {
              if (e.key !== "Enter") return
              e.preventDefault()
              if (own && (fresh || !found.length)) add(typed)
              else if (found.length) add(found[0])
              else if (!typed) apply()
            }}
          />
          <div className="flex max-h-52 min-h-0 flex-col overflow-y-auto rounded-md border p-1">
            {own && (
              <Button variant="ghost" className="h-10 justify-start gap-3 px-3" onClick={() => add(typed)}>
                <Mark label={typed} />
                Add "{typed}"
              </Button>
            )}
            {found.map((k) => (
              <Button key={k} variant="ghost" className="h-10 flex-none justify-start gap-3 px-3" onClick={() => add(k)}>
                <span className="flex w-5 justify-center">
                  <Mark label={k} />
                </span>
                {k}
              </Button>
            ))}
            {!own && !found.length && <p className="px-3 py-2 text-sm text-muted-foreground">Every counter by that name is already on the card.</p>}
          </div>
          {!!draft.length && (
            <div className="flex flex-col">
              {draft.map((c) => (
                <Stepper key={c.label} name={c.label} n={c.n} onStep={(by) => step(c.label, by)} />
              ))}
            </div>
          )}
        </div>
        <DialogFooter>
          <Button onClick={apply}>Apply Changes</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
