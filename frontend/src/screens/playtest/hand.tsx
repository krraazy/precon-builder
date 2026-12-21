import { cn } from "cn"
import { ChevronDown } from "lucide-react"
import { useEffect, useRef, useState, type PointerEvent, type RefObject } from "react"

import { Button } from "@/components/ui/button"
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSub, DropdownMenuSubContent, DropdownMenuSubTrigger, DropdownMenuTrigger } from "@/components/ui/dropdown-menu"

import { CardTile } from "./card-tile"
import { useTable } from "./store"
import type { TableCard } from "./types"

const item = "h-10 gap-3 px-3"
const none: string[] = []

/** The hand floats over the bottom of the battlefield. At rest it is tucked away: about half of each card shows
 *  above the window's edge. Moving the pointer onto it brings the whole hand up and makes it bigger; the card under
 *  the pointer stands upright, rises, grows and lights up, and its neighbours step aside. The cards lie in a fan, as in MTG
 *  Arena (the user's pick, 2026-12-21): on an arc, evenly spaced, each casting a soft shadow on the one before. Only the cards take clicks: the battlefield around them
 *  stays live. A card is dragged out of the hand, or played with a double click. Every size follows --hand-w.
 *  While a card is dragged, the hand comes up and shows where to drop it only once the card is close to it, so picking
 *  a card up on the battlefield leaves the hand tucked away (the user's ask, 2026-12-21). On a touch screen a tap on a
 *  card does what the pointer does: the hand comes up with that card pointed, until a touch elsewhere. */
export function Hand({ cards, lifted, dragging, ghost, onPoint, onGrab, onView }: { cards: TableCard[]; /** The card being dragged. */ lifted: string | null; /** Some card is being dragged. */ dragging: boolean; /** The dragged card's copy that follows the pointer. */ ghost: RefObject<HTMLDivElement | null>; onPoint: (id: string | null) => void; onGrab: (e: PointerEvent<HTMLElement>, card: TableCard) => void; /** Opens the hand in the side panel. */ onView: () => void }) {
  const { move, moveAll, sortHand, discardRandom, revealHand } = useTable()
  const arriving = useTable((t) => t.drew?.ids) ?? none
  const [open, setOpen] = useState(false)
  const [over, setOver] = useState<number | null>(null)
  const [near, setNear] = useState(false)
  const column = useRef<HTMLDivElement>(null)
  const row = useRef<HTMLDivElement>(null)
  /** Where a finger touched a card: a touch that ends close by is a tap, not a drag. */
  const touched = useRef<{ x: number; y: number } | null>(null)
  // A finger has no hover: a tap on a card brings the hand up with that card pointed, and a touch anywhere else on
  // the table puts it back down.
  useEffect(() => {
    if (!open) return
    const away = (e: globalThis.PointerEvent) => {
      if (e.pointerType === "mouse" || column.current?.contains(e.target as Node)) return
      setOpen(false)
      setOver(null)
      onPoint(null)
    }
    window.addEventListener("pointerdown", away, true)
    return () => window.removeEventListener("pointerdown", away, true)
  }, [open, onPoint])
  // While a card is dragged, watch how close it is to the hand. Close means the dragged card reaches within a quarter
  // of a card of the hand's cards, or, for a small or empty hand, of a band three cards wide at the bottom middle.
  // Once the hand is up it reaches higher, so the card has to be taken clearly away before the hand tucks back.
  useEffect(() => {
    if (!dragging) return
    const watch = () => {
      const card = ghost.current?.getBoundingClientRect()
      const hand = row.current?.getBoundingClientRect()
      const all = column.current?.getBoundingClientRect()
      if (!card || !hand || !all || !card.width) return
      const u = card.width
      const middle = all.left + all.width / 2
      const left = Math.min(hand.left, middle - 1.5 * u) - u / 4
      const right = Math.max(hand.right, middle + 1.5 * u) + u / 4
      const top = Math.min(hand.top, window.innerHeight - 0.8 * u) - u / 4
      setNear(card.bottom > top && card.right > left && card.left < right)
    }
    window.addEventListener("pointermove", watch)
    return () => {
      window.removeEventListener("pointermove", watch)
      setNear(false)
    }
  }, [dragging, ghost])
  const close = dragging && near
  // The more cards, the tighter the overlap, so the hand never grows past about half of the room left of the piles.
  const overlap = cards.length > 1 ? `min(var(--hand-w) * -0.2, ((100vw - var(--piles-w) - 6rem) * 0.55 - var(--hand-w)) / ${cards.length - 1} - var(--hand-w))` : "0px"
  const slide = "transition-[translate,scale] duration-200 ease-out"
  const half = (cards.length - 1) / 2 || 1
  // The whole fan opens wider with more cards, up to a point.
  const spread = Math.min(11, 1.6 * cards.length)
  const up = open || close
  return (
    <div className="pointer-events-none absolute inset-x-0 bottom-0 z-30 flex justify-center pr-(--piles-w)">
      {/* At rest the whole hand sits half a card (0.7 of its width) below the edge. */}
      <div ref={column} className={cn("flex flex-col items-start gap-2", slide)} style={{ translate: up ? "0 0" : "0 calc(var(--hand-w) * 0.7)" }}>
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button
              variant="outline"
              className={cn("pointer-events-auto h-8 gap-1 bg-card/85 px-2 text-sm font-medium backdrop-blur-sm", slide)}
              // Stays clear of the cards as they grow.
              style={{ translate: open ? "0 calc(var(--hand-w) * -0.8)" : "0 0" }}
            >
              Hand
              <span className="font-normal text-muted-foreground tabular-nums">({cards.length})</span>
              <ChevronDown strokeWidth={1.5} className="text-muted-foreground" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="start" side="top" className="w-60 p-1.5">
            <DropdownMenuItem className={item} disabled={!cards.length} onSelect={revealHand}>
              Reveal Hand
            </DropdownMenuItem>
            <DropdownMenuItem className={item} disabled={!cards.length} onSelect={discardRandom}>
              Discard Random
            </DropdownMenuItem>
            <DropdownMenuSub>
              <DropdownMenuSubTrigger className={item}>Move All To</DropdownMenuSubTrigger>
              <DropdownMenuSubContent className="w-56 p-1.5">
                <DropdownMenuItem className={item} onSelect={() => moveAll("hand", "battlefield")}>
                  Battlefield
                </DropdownMenuItem>
                <DropdownMenuItem className={item} onSelect={() => moveAll("hand", "graveyard")}>
                  Graveyard
                </DropdownMenuItem>
                <DropdownMenuItem className={item} onSelect={() => moveAll("hand", "exile")}>
                  Exile
                </DropdownMenuItem>
                <DropdownMenuItem className={item} onSelect={() => moveAll("hand", "library")}>
                  Library, shuffled in
                </DropdownMenuItem>
              </DropdownMenuSubContent>
            </DropdownMenuSub>
            <DropdownMenuItem className={item} disabled={!cards.length} onSelect={onView}>
              View all
            </DropdownMenuItem>
            <DropdownMenuSub>
              <DropdownMenuSubTrigger className={item}>Sort Hand</DropdownMenuSubTrigger>
              <DropdownMenuSubContent className="w-56 p-1.5">
                <DropdownMenuItem className={item} onSelect={() => sortHand("type")}>
                  Lands first, then by name
                </DropdownMenuItem>
                <DropdownMenuItem className={item} onSelect={() => sortHand("name")}>
                  By name
                </DropdownMenuItem>
                <DropdownMenuItem className={item} onSelect={() => sortHand("mv")}>
                  By mana value
                </DropdownMenuItem>
              </DropdownMenuSubContent>
            </DropdownMenuSub>
          </DropdownMenuContent>
        </DropdownMenu>
        <div
          ref={row}
          data-drop="hand"
          className={cn("pointer-events-auto flex origin-bottom rounded-t-lg", slide, open && !dragging && "scale-115", close && "min-h-[calc(var(--hand-w)*1.4)] min-w-[calc(var(--hand-w)*3)] outline outline-1 outline-input hover:outline-foreground")}
          onPointerEnter={(e) => e.pointerType === "mouse" && setOpen(true)}
          onPointerLeave={(e) => {
            if (e.pointerType !== "mouse") return
            setOpen(false)
            setOver(null)
            onPoint(null)
          }}
        >
          {cards.map((c, i) => {
            const shift = dragging || over === null || over === i ? 0 : i < over ? -0.2 : 0.2
            const big = over === i && !dragging
            // The fan: each card turned a little more the further it lies from the middle, and a little lower.
            const t = (i - (cards.length - 1) / 2) / half
            const angle = t * spread
            return (
              <div
                key={c.id}
                data-angle={angle}
                // A card just drawn makes its room and stays unseen until its flight lands (.hand-arriving).
                className={cn("hand-slot w-(--hand-w) origin-bottom", big ? "z-50" : "z-0", arriving.includes(c.id) && "hand-arriving")}
                style={{ marginLeft: i ? `calc(${overlap})` : 0, rotate: `${angle}deg`, translate: `calc(var(--hand-w) * ${shift}) calc(var(--hand-w) * ${t * t * 0.1})`, "--i": Math.min(arriving.indexOf(c.id), 7) } as React.CSSProperties}
                onPointerEnter={(e) => {
                  if (e.pointerType !== "mouse") return
                  setOver(i)
                  onPoint(c.id)
                }}
                onPointerDown={(e) => {
                  touched.current = e.pointerType === "mouse" ? null : { x: e.clientX, y: e.clientY }
                  onGrab(e, c)
                }}
                onPointerUp={(e) => {
                  const at = touched.current
                  touched.current = null
                  if (!at || Math.hypot(e.clientX - at.x, e.clientY - at.y) > 8) return
                  setOpen(true)
                  setOver(i)
                  onPoint(c.id)
                }}
              >
                {/* The pointed card stands upright, rises clear of the fan and grows. Its place in the fan (the slot
                    above) stays put, so the pointer never falls off it. */}
                <div className="hand-card origin-bottom rounded-md" style={{ rotate: big ? `${-angle}deg` : "0deg", translate: big ? "0 -14%" : "0 0", scale: big ? "1.25" : "1" }}>
                  <CardTile card={c} size="hand" pointed={big} lifted={lifted === c.id} onDoubleClick={() => move(c.id, "battlefield")} />
                </div>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
