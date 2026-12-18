import { ArrowLeftRight, Check, Plus, Tag, Undo2 } from "lucide-react"
import { useState } from "react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Input } from "@/components/ui/input"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Separator } from "@/components/ui/separator"
import { Skeleton } from "@/components/ui/skeleton"
import { cardImage } from "@/lib/card-image"
import { cn } from "@/lib/utils"
import type { DeckCard } from "@/mocks/deck"

import { manaText, price } from "./format"

/** Why the card is in the deck: the builder's top three reasons, then each number on its own row with a bar. */
function WhyHere({ card }: { card: DeckCard }) {
  const reasons = card.reasons ?? []
  const stats = card.stats ?? []
  if (!reasons.length && !stats.length) return null
  return (
    <div className="mt-4 rounded-md border bg-background p-3">
      <p className="text-xs font-medium text-muted-foreground">Why it's here</p>
      {reasons.length > 0 && (
        <ul className="mt-2 flex flex-col gap-1.5">
          {reasons.map((reason) => (
            <li key={reason} className="flex gap-2 text-sm leading-5">
              <Check className="mt-0.5 size-4 shrink-0 text-muted-foreground" />
              {reason}
            </li>
          ))}
        </ul>
      )}
      {stats.length > 0 && (
        <dl className={cn("flex flex-col gap-3", reasons.length > 0 && "mt-3 border-t pt-3")}>
          {stats.map((stat) => (
            <div key={stat.label}>
              <div className="flex items-baseline justify-between gap-3">
                <dt className="text-xs text-muted-foreground">{stat.label}</dt>
                <dd className="text-sm font-semibold">{stat.value}</dd>
              </div>
              <div className="mt-1.5 h-1 rounded-sm bg-elevated">
                <div className="h-full rounded-sm bg-foreground/70" style={{ width: `${Math.round(stat.share * 100)}%` }} />
              </div>
            </div>
          ))}
        </dl>
      )}
    </div>
  )
}

/** The player's own tags for this card. The builder only suggests; primer tags belong to the audit. */
function Tags({ card, allTags, onToggle }: { card: DeckCard; allTags: string[]; onToggle: (tag: string) => void }) {
  const [draft, setDraft] = useState("")
  const tags = card.tags ?? []
  const add = () => {
    const tag = draft.trim()
    if (tag && !tags.includes(tag)) onToggle(tag)
    setDraft("")
  }
  return (
    <div className="mt-4">
      <div className="flex items-center justify-between gap-2">
        <p className="text-xs font-medium text-muted-foreground">Your tags</p>
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" className="-mr-2 px-3 text-muted-foreground">
              <Tag />
              Edit tags
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-60">
            <DropdownMenuLabel>Tags in this deck</DropdownMenuLabel>
            {allTags.map((tag) => (
              <DropdownMenuCheckboxItem
                key={tag}
                className="h-10"
                checked={tags.includes(tag)}
                onCheckedChange={() => onToggle(tag)}
                onSelect={(e) => e.preventDefault()}
              >
                {tag}
              </DropdownMenuCheckboxItem>
            ))}
            <DropdownMenuSeparator />
            <form
              className="flex gap-2 p-1"
              onSubmit={(e) => {
                e.preventDefault()
                add()
              }}
            >
              <Input
                placeholder="New tag"
                aria-label="New tag"
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                onKeyDown={(e) => e.stopPropagation()}
              />
              <Button type="submit" variant="outline" size="icon" aria-label="Add tag">
                <Plus />
              </Button>
            </form>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
      <div className="mt-1 flex flex-wrap gap-2">
        {tags.length ? (
          tags.map((tag) => (
            <Badge key={tag} variant="secondary">
              {tag}
            </Badge>
          ))
        ) : (
          <span className="text-sm text-muted-foreground">No tags yet</span>
        )}
      </div>
    </div>
  )
}

/** The picked card, why it is in the deck, and what it could be swapped for. */
export function CardPanel({
  card,
  swaps,
  allTags,
  onToggleTag,
  disabled,
  onSwap,
  onUndo,
  replaced,
}: {
  card: DeckCard
  /** null while the builder is looking for alternatives. */
  swaps: DeckCard[] | null
  allTags: string[]
  onToggleTag: (tag: string) => void
  disabled: boolean
  onSwap: (next: DeckCard) => void
  onUndo?: () => void
  replaced: string | null
}) {
  return (
    <Card className="gap-0 py-0">
      <CardContent className="p-4">
        {card.image && (
          <img src={cardImage(card.image)} alt={card.name} className="mx-auto block aspect-[5/7] w-full max-w-44 rounded-md border object-cover" />
        )}
        <div className="mt-4 flex items-start justify-between gap-3">
          <div className="min-w-0">
            <h2 className="text-base leading-6 font-semibold tracking-tight">{card.name}</h2>
            <p className="text-sm text-muted-foreground">{card.typeLine}</p>
          </div>
          <span className="shrink-0 text-sm text-muted-foreground">{manaText(card.manaCost)}</span>
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <Badge variant="secondary">{card.job}</Badge>
          {card.type !== "Land" && <Badge variant="outline">MV {card.mv}</Badge>}
          <Badge variant="outline">{price(card.price)}</Badge>
        </div>
        <Tags key={card.name} card={card} allTags={allTags} onToggle={onToggleTag} />
        <WhyHere card={card} />
        {onUndo && (
          <Button variant="outline" className="mt-4 w-full" disabled={disabled} onClick={onUndo}>
            <Undo2 />
            {replaced ? `Put ${replaced} back` : "Undo this swap"}
          </Button>
        )}
      </CardContent>
      <Separator />
      <CardHeader className="px-4 pt-4 pb-2">
        <CardTitle className="text-sm font-medium">Swap for</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-1 px-2 pb-2">
        {swaps === null && [0, 1, 2, 3].map((n) => <Skeleton key={n} className="h-12 rounded-md" />)}
        {swaps?.length === 0 && <p className="px-2 pb-2 text-sm text-muted-foreground">The builder has no other card for this slot.</p>}
        {(swaps ?? []).map((swap) => (
          <Button
            key={swap.name}
            variant="ghost"
            title={swap.why}
            disabled={disabled}
            onClick={() => onSwap(swap)}
            className="h-auto min-h-12 w-full justify-between gap-3 px-2 py-2 text-left font-normal"
          >
            <span className="min-w-0">
              <span className="block truncate font-medium">{swap.name}</span>
              <span className="block truncate text-xs text-muted-foreground">
                {swap.type} · {swap.type === "Land" ? "Land" : `MV ${swap.mv}`} · {price(swap.price)}
              </span>
            </span>
            <ArrowLeftRight className="text-muted-foreground" />
          </Button>
        ))}
      </CardContent>
    </Card>
  )
}
