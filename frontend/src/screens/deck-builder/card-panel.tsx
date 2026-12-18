import { ArrowLeftRight, Check } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Separator } from "@/components/ui/separator"
import { cn } from "@/lib/utils"
import type { DeckCard } from "@/mocks/deck"

import { manaText, price } from "./format"

/** Why the card is in the deck: the reasons in plain words, then each number on its own row with a bar. */
function WhyHere({ card }: { card: DeckCard }) {
  const reasons = card.reasons ?? []
  const stats = card.stats ?? []
  if (!reasons.length && !stats.length && !card.matchesText) return null
  return (
    <div className="mt-4 rounded-md border bg-background p-3">
      <p className="text-xs font-medium text-muted-foreground">Why it's here</p>
      {(reasons.length > 0 || card.matchesText) && (
        <ul className="mt-2 flex flex-col gap-1.5">
          {reasons.map((reason) => (
            <li key={reason} className="flex gap-2 text-sm leading-5">
              <Check className="mt-0.5 size-4 shrink-0 text-muted-foreground" />
              {reason}
            </li>
          ))}
          {card.matchesText && (
            <li className="flex gap-2 text-sm leading-5">
              <Check className="mt-0.5 size-4 shrink-0 text-muted-foreground" />
              Its text matches what the commander does
            </li>
          )}
        </ul>
      )}
      {stats.length > 0 && (
        <dl className={cn("flex flex-col gap-3", (reasons.length > 0 || card.matchesText) && "mt-3 border-t pt-3")}>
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

/** The picked card, why it is in the deck, and what it could be swapped for. */
export function CardPanel({ card, swaps }: { card: DeckCard; swaps: DeckCard[] }) {
  return (
    <Card className="gap-0 py-0">
      <CardContent className="p-4">
        {card.image && (
          <img src={card.image} alt={card.name} className="mx-auto block aspect-[5/7] w-full max-w-44 rounded-md border object-cover" />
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
        <WhyHere card={card} />
      </CardContent>
      <Separator />
      <CardHeader className="px-4 pt-4 pb-2">
        <CardTitle className="text-sm font-medium">Swap for</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-1 px-2 pb-2">
        {swaps.map((swap) => (
          <Button key={swap.name} variant="ghost" className="h-auto min-h-12 w-full justify-between gap-3 px-2 py-2 text-left font-normal">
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
