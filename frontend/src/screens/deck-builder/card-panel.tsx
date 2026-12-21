import { ArrowDownToLine, ArrowUpFromLine, Crown, ExternalLink, Image, Minus, Plus, Tag, Trash2 } from "lucide-react"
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
import { Card, CardContent } from "@/components/ui/card"
import { Separator } from "@/components/ui/separator"
import { cardImage } from "@/lib/card-image"

import { manaText, price } from "./format"
import { FLAGS, type DeckCard } from "./view"

/** The player's own tags for this card: any words they like. Core Engine tags belong to the audit. */
function Tags({ card, allTags, disabled, onToggle }: { card: DeckCard; allTags: string[]; disabled: boolean; onToggle: (tag: string) => void }) {
  const [draft, setDraft] = useState("")
  const tags = card.tags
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
            <Button variant="ghost" className="-mr-2 px-3 text-muted-foreground" disabled={disabled}>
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

/** The picked card: what it says, how many, the player's tags, and taking it out. */
export function CardPanel({
  card,
  allTags,
  disabled,
  onQty,
  onToggleTag,
  onLead,
  onMove,
  onArt,
}: {
  card: DeckCard
  allTags: string[]
  disabled: boolean
  onQty: (qty: number) => void
  onToggleTag: (tag: string) => void
  /** Make this card the commander, or stop it being one. */
  onLead: (lead: boolean) => void
  /** Into the deck (true), or out to the Considering pile. */
  onMove: (intoDeck: boolean) => void
  /** Open the art picker. */
  onArt: () => void
}) {
  return (
    <Card className="gap-0 py-0">
      <CardContent className="p-4">
        {card.image && (
          <img src={cardImage(card.image)} alt={card.name} className="mx-auto block aspect-[5/7] w-full max-w-52 rounded-md border object-cover" />
        )}
        <div className="mt-4 flex items-start justify-between gap-3">
          <div className="min-w-0">
            <h2 className="text-base leading-6 font-semibold tracking-tight">{card.name}</h2>
            <p className="text-sm text-muted-foreground">{card.typeLine}</p>
          </div>
          <span className="shrink-0 text-sm text-muted-foreground">{manaText(card.manaCost)}</span>
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-2">
          {card.commander && <Badge variant="secondary">Commander</Badge>}
          {card.considering && <Badge variant="secondary">Considering</Badge>}
          {card.type !== "Land" && <Badge variant="outline">MV {card.mv}</Badge>}
          {card.pt && <Badge variant="outline">{card.pt}</Badge>}
          <Badge variant="outline">{price(card.price)}</Badge>
        </div>
        {card.flags.map((flag) => (
          <p key={flag} className="mt-3 rounded-md bg-warn-surface px-3 py-2 text-sm text-warn">
            {FLAGS[flag] ?? flag}
          </p>
        ))}
        {card.text && <p className="mt-4 text-sm leading-5 whitespace-pre-line text-muted-foreground">{card.text}</p>}
        {!card.commander && <Tags key={card.name} card={card} allTags={allTags} disabled={disabled} onToggle={onToggleTag} />}
      </CardContent>
      <Separator />
      <CardContent className="flex flex-col gap-2 p-4">
        {!card.commander && (
          <div className="flex items-center justify-between gap-2">
            <span className="text-sm">Copies</span>
            <div className="flex items-center gap-1">
              <Button variant="outline" size="icon" className="size-10" aria-label="One fewer" disabled={disabled || card.qty <= 1} onClick={() => onQty(card.qty - 1)}>
                <Minus />
              </Button>
              <span className="w-8 text-center text-sm font-semibold">{card.qty}</span>
              <Button variant="outline" size="icon" className="size-10" aria-label="One more" disabled={disabled || card.qty >= 99} onClick={() => onQty(card.qty + 1)}>
                <Plus />
              </Button>
            </div>
          </div>
        )}
        {card.commander ? (
          <Button variant="outline" className="w-full" disabled={disabled} onClick={() => onLead(false)}>
            <Crown />
            Remove as commander
          </Button>
        ) : (
          card.canLead && (
            <Button variant="outline" className="w-full" disabled={disabled} onClick={() => onLead(true)}>
              <Crown />
              Make it the commander
            </Button>
          )
        )}
        {!card.commander && (
          <Button variant="outline" className="w-full" disabled={disabled} onClick={() => onMove(card.considering)}>
            {card.considering ? <ArrowUpFromLine /> : <ArrowDownToLine />}
            {card.considering ? "Put it in the deck" : "Move to Considering"}
          </Button>
        )}
        <Button variant="outline" className="w-full" disabled={disabled || !card.image} onClick={onArt}>
          <Image />
          {card.printing ? `Change the art (${card.printing})` : "Change the art"}
        </Button>
        {!card.commander && (
          <Button variant="outline" className="w-full" disabled={disabled} onClick={() => onQty(0)}>
            <Trash2 />
            {card.considering ? "Remove it" : "Remove from the deck"}
          </Button>
        )}
        {card.link && (
          <Button variant="ghost" className="w-full text-muted-foreground" asChild>
            <a href={card.link} target="_blank" rel="noreferrer">
              <ExternalLink />
              See it on Scryfall
            </a>
          </Button>
        )}
      </CardContent>
    </Card>
  )
}
