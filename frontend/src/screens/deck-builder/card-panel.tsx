import { ArrowLeftRight } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Separator } from "@/components/ui/separator"
import type { DeckCard } from "@/mocks/deck"

import { manaText, price } from "./format"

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
        {card.why && (
          <div className="mt-4">
            <p className="text-xs font-medium text-muted-foreground">Why it's here</p>
            <p className="mt-1 text-sm leading-5">{card.why}</p>
          </div>
        )}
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
