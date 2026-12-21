import { cn } from "cn"
import { ChevronDown, Minus, Plus, Settings, X } from "lucide-react"
import { useEffect, useRef, useState, type PointerEvent } from "react"

import { deckApi, type DeckSummary } from "@/api/deck"
import { Button } from "@/components/ui/button"
import {
  ContextMenu,
  ContextMenuContent,
  ContextMenuItem,
  ContextMenuSeparator,
  ContextMenuShortcut,
  ContextMenuSub,
  ContextMenuSubContent,
  ContextMenuSubTrigger,
  ContextMenuTrigger,
} from "@/components/ui/context-menu"
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuSub,
  DropdownMenuSubContent,
  DropdownMenuSubTrigger,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Input } from "@/components/ui/input"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { cardImage } from "@/lib/card-image"
import { sampleDeck } from "@/mocks/deck"
import { toDeck } from "@/screens/deck-builder/view"

import { CardGlass, CardTile } from "./card-tile"
import { CounterBadges, CountersDialog } from "./counters"
import { AmountDialog, LogSheet, RestartDialog, TokenDialog } from "./dialogs"
import { useDrag } from "./drag"
import { DrawFlight } from "./flight"
import { Hand } from "./hand"
import { OpeningHand } from "./opening"
import { ASK, type Asking } from "./asking"
import { LibraryMenu } from "./library-menu"
import { Stats, StatSteppers } from "./stats"
import { Stepper } from "./stepper"
import { ContinueGame, GameSetup } from "./setup"
import { find, hasGame, useTable, type SeatCounter } from "./store"
import { ActionsMenu, QuickActions } from "./toolbar"
import type { Seat, TableCard, ZoneName } from "./types"
import { PilePanel, type Viewing } from "./viewer"

type Rect = { x: number; y: number; w: number; h: number }

const label = "h-7 gap-1 px-1.5 text-xs font-medium"
const item = "h-10 gap-3 px-3"
const SEAT_COUNTERS: [SeatCounter, string][] = [
  ["poison", "Poison"],
  ["energy", "Energy"],
  ["experience", "Experience"],
  ["casts", "Commander casts"],
  ["storm", "Storm count"],
]

/** A pile: its name and count open a menu, and its top card lies in a recessed slot that takes dropped cards. The
 *  top card can be dragged off. The slot's size follows the window's height (.zone-slot), so the four piles fit. */
function Pile({
  zone,
  name,
  cards,
  faceDown,
  lifted,
  menu,
  hint,
  onPoint,
  onGrab,
  onClick,
  onDoubleClick,
}: {
  zone: ZoneName
  name: string
  cards: TableCard[]
  faceDown?: boolean
  lifted: string | null
  /** The pile's own menu. Without one, the name is plain. */
  menu?: React.ReactNode
  /** What a click and a right-click do, said on hover. */
  hint?: string
  onPoint: (id: string | null) => void
  onGrab: (e: PointerEvent<HTMLElement>, card: TableCard) => void
  onClick?: () => void
  onDoubleClick?: () => void
}) {
  // While its top card is being dragged, the pile shows the card under it.
  const pile = cards.filter((c) => c.id !== lifted)
  const top = pile.at(-1)
  const shown = top && !faceDown && !top.faceDown && top.image
  return (
    <div className="flex flex-col items-end">
      {menu ? (
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" className={label}>
              {name}
              <span className="font-normal text-muted-foreground tabular-nums">({cards.length})</span>
              <ChevronDown strokeWidth={1.5} className="text-muted-foreground" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-60 p-1.5" onCloseAutoFocus={(e) => e.preventDefault()}>
            {menu}
          </DropdownMenuContent>
        </DropdownMenu>
      ) : (
        <span className={cn(label, "flex items-center")}>{name}</span>
      )}
      <Tooltip open={hint ? undefined : false}>
        <TooltipTrigger asChild>
          <Button
            variant="ghost"
            data-drop={zone}
            data-card={shown ? top.id : undefined}
            aria-label={shown ? `${name}: ${top.name} on top` : name}
            className="zone-slot relative touch-none overflow-hidden rounded-lg border border-input bg-card/85 p-0 shadow-inner backdrop-blur-sm group-data-dragging/mat:hover:border-foreground"
            onPointerEnter={() => shown && onPoint(top.id)}
            onPointerLeave={() => onPoint(null)}
            onPointerDown={(e) => cards.at(-1) && onGrab(e, cards.at(-1)!)}
            onClick={onClick}
            onDoubleClick={onDoubleClick}
          >
            {shown ? <img src={cardImage(top.image!)} alt="" draggable={false} className="size-full object-cover" /> : top ? <span className="absolute inset-1.5 rounded-md border border-input" /> : null}
          </Button>
        </TooltipTrigger>
        <TooltipContent side="left">{hint}</TooltipContent>
      </Tooltip>
    </div>
  )
}

/** The life total: a step either way, or click the number and type one. */
function Life({ seat }: { seat: Seat }) {
  const { life, setLife } = useTable()
  const [typing, setTyping] = useState<string | null>(null)
  const done = () => {
    if (typing !== null && typing.trim() !== "") setLife(Number(typing))
    setTyping(null)
  }
  return (
    <>
      <Button variant="ghost" size="icon" aria-label="Life down" onClick={() => life(-1)}>
        <Minus strokeWidth={1.5} />
      </Button>
      {typing === null ? (
        <Button variant="ghost" aria-label="Life total" className="w-12 px-0 text-lg font-semibold tracking-tight tabular-nums" onClick={() => setTyping(String(seat.life))}>
          {seat.life}
        </Button>
      ) : (
        <Input
          autoFocus
          inputMode="numeric"
          aria-label="Life total"
          value={typing}
          onChange={(e) => setTyping(e.target.value.replace(/[^\d-]/g, ""))}
          onFocus={(e) => e.target.select()}
          onBlur={done}
          onKeyDown={(e) => {
            if (e.key === "Enter") done()
            if (e.key === "Escape") setTyping(null)
          }}
          className="h-10 w-14 px-1 text-center text-lg font-semibold tabular-nums"
        />
      )}
      <Button variant="ghost" size="icon" aria-label="Life up" onClick={() => life(1)}>
        <Plus strokeWidth={1.5} />
      </Button>
    </>
  )
}

/** A dice roll or coin flip, shown for a moment under the top bar. */
function Flash() {
  const flash = useTable((s) => s.flash)
  const [gone, setGone] = useState(0)
  useEffect(() => {
    if (!flash) return
    const t = window.setTimeout(() => setGone(flash.id), 2500)
    return () => window.clearTimeout(t)
  }, [flash])
  if (!flash || gone === flash.id) return null
  return (
    <div role="status" className="pointer-events-none absolute top-18 left-1/2 z-40 -translate-x-1/2 rounded-lg border bg-card px-4 py-2 text-lg font-semibold tabular-nums">
      {flash.text}
    </div>
  )
}

/** The Playtest section: the new game screen while a game is being set up (or before there is one), otherwise the
 *  table, which asks first after a reload whether to go on with the saved game. */
export function Playtest({ onClose }: { onClose: () => void }) {
  const setup = useTable((t) => t.setup)
  const game = useTable((t) => t.game)
  if (setup || !hasGame(game)) return <GameSetup onClose={onClose} />
  return (
    <>
      <Table onClose={onClose} />
      <ContinueGame />
    </>
  )
}

/** The playtest table. The battlefield is the whole window, like a playmat, and everything else floats on it: a
 *  glass top bar, the four piles down the right edge, and the hand along the bottom. Cards are dragged anywhere,
 *  tapped with a double click, and sent to a pile from the right-click menu or with a key while the pointer is on
 *  them. Nothing here knows the rules: the player makes every move, each one is logged and can be undone. With more
 *  than one deck at the table, the deck's name switches seats. */
function Table({ onClose }: { onClose: () => void }) {
  // ?actions on the address pins the menu open, for screenshots.
  const pinned = window.location.search.includes("actions") || undefined
  const table = useTable()
  const { game, settings, move } = table
  /** The highlighted cards: keys, the right-click menu and a drag act on all of them together. */
  const [selected, setSelected] = useState<string[]>([])
  /** The box being drawn on the battlefield to highlight cards, in window pixels, and the cards it touches so far:
   *  they light up as it catches them. */
  const [box, setBox] = useState<(Rect & { caught: string[] }) | null>(null)
  const boxed = useRef(false)
  const [asking, setAsking] = useState<Asking | null>(null)
  const [pointed, setPointed] = useState<string | null>(null)
  /** The card the right-click menu is about; none when the table itself was clicked. */
  const [menuCard, setMenuCard] = useState<string | null>(null)
  /** The right-click menu is open: the card it is about stays lit while the pointer is on the menu. */
  const [menuOpen, setMenuOpen] = useState(false)
  /** The right-click was on the library pile: the menu is the library's own. */
  const [menuLibrary, setMenuLibrary] = useState(false)
  const [viewing, setViewing] = useState<Viewing | null>(null)
  const [tokens, setTokens] = useState(false)
  /** The cards whose counters are being edited, and whether the dialog opened to name a new one. */
  const [countering, setCountering] = useState<{ ids: string[]; fresh: boolean } | null>(null)
  const [log, setLog] = useState(false)
  const [restart, setRestart] = useState(false)
  const [decks, setDecks] = useState<DeckSummary[]>([])
  const field = useRef<HTMLDivElement>(null)
  const probe = useRef<HTMLDivElement>(null)

  const mine = game.seats.find((s) => s.id === game.viewing) ?? game.seats[0]
  const chosen = selected.filter((id) => mine.zones.battlefield.some((c) => c.id === id))
  /** The cards that show lit: while a box is being drawn, the ones it touches; otherwise the highlighted ones. */
  const lit = box ? box.caught : chosen
  /** The cards an action on this one covers: the whole highlighted group when it is part of it. */
  const group = (id: string) => (chosen.length > 1 && chosen.includes(id) ? chosen : [id])
  const others = game.seats.filter((s) => s.id !== mine.id)
  const { drag, start, setGhost, just, ghost } = useDrag({
    field,
    probe,
    snap: settings.snap,
    onDrop: (d, drop) => {
      const ids = group(d.card.id)
      // A highlighted group slides together, or goes to the pile together.
      if (ids.length > 1 && drop.zone === "battlefield") table.shift(ids, (drop.x ?? 0) - (d.card.x ?? 0), (drop.y ?? 0) - (d.card.y ?? 0))
      else if (ids.length > 1) move(ids, drop.zone)
      else move(d.card.id, drop.zone, { x: drop.x, y: drop.y })
    },
  })
  const lifted = drag?.card.id ?? null
  const carried = drag ? group(drag.card.id) : []
  const busy = !!mine.opening || tokens || log || restart || !!asking || !!countering
  // How far the board reaches, in card widths.
  const reach = { x: Math.max(0, ...mine.zones.battlefield.map((c) => c.x ?? 0)), y: Math.max(0, ...mine.zones.battlefield.map((c) => c.y ?? 0)) }
  const all = Object.values(mine.zones).flat()
  // No large card while a card is dragged or a box is drawn: it would cover the cards on the way.
  const preview = drag || box ? undefined : all.find((c) => c.id === pointed && !c.faceDown && c.image)
  const about = menuCard ? find(game, menuCard) : null
  const these = about ? group(about.card.id) : []
  const counted = mine.zones.battlefield.some((c) => these.includes(c.id) && c.counters?.length)

  /** A key pressed while the pointer is on a card acts on that card; the others are the turn's own. */
  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement
      // Typing, an open menu or dialog, and the top bar's own buttons keep their keys.
      if (busy || el.closest("input, textarea, [role=menu], [role=dialog]")) return
      const t = useTable.getState()
      const key = e.key.toLowerCase()
      // A top bar button that has the focus is pressed by Space and Enter, as buttons are.
      if ((key === " " || key === "enter") && el.closest("header")) return
      if ((e.metaKey || e.ctrlKey) && key === "z") {
        e.preventDefault()
        return e.shiftKey ? t.redo() : t.undo()
      }
      // The card under the pointer, with its group when it is highlighted; otherwise the highlighted cards.
      const ids = pointed ? group(pointed) : chosen
      // Every counter on the card at once: Ctrl with 1 (one more), 3 (one fewer) or 2 (twice as many).
      const all = ({ "1": "up", "3": "down", "2": "double" } as const)[key]
      if (e.ctrlKey && !e.metaKey && !e.altKey && all && ids.length) {
        e.preventDefault()
        return t.counters(ids, all)
      }
      if (e.metaKey || e.ctrlKey || e.altKey) return
      if (key === "escape") return setSelected([])
      const card: Record<string, () => void> = ids.length
        ? {
            t: () => t.tap(ids),
            b: () => t.move(ids, "battlefield"),
            h: () => t.move(ids, "hand"),
            g: () => t.move(ids, "graveyard"),
            e: () => t.move(ids, "exile"),
            l: () => t.move(ids, "library", { pos: e.shiftKey ? "bottom" : "top" }),
            j: () => setCountering({ ids, fresh: e.shiftKey }),
            "+": () => t.counter(ids, "+1/+1", 1),
            "=": () => t.counter(ids, "+1/+1", 1),
            "-": () => t.counter(ids, "-1/-1", 1),
            _: () => t.counter(ids, "-1/-1", 1),
          }
        : {}
      const turn: Record<string, () => void> = {
        d: () => t.draw(),
        s: t.shuffle,
        f: () => setViewing({ zone: "library" }),
        v: () => setViewing({ zone: "library" }),
        p: () => setAsking(e.shiftKey ? "bottom" : "top"),
        u: t.untapAll,
        m: () => t.game.turn === 1 && t.mulligan(),
        " ": t.nextTurn,
        enter: t.nextTurn,
      }
      const run = card[key] ?? turn[key]
      if (!run) return
      e.preventDefault()
      // A tapped card stays under the pointer and highlighted; a moved one is gone from there.
      if (card[key] && "bhgel".includes(key)) setPointed(null)
      run()
    }
    // A card that was clicked keeps the focus: Space must not also press it.
    const up = (e: KeyboardEvent) => {
      if (e.key === " " && (e.target as HTMLElement).closest("[data-card]")) e.preventDefault()
    }
    window.addEventListener("keydown", down)
    window.addEventListener("keyup", up)
    return () => {
      window.removeEventListener("keydown", down)
      window.removeEventListener("keyup", up)
    }
  })

  /** A click highlights one card; with Shift, Cmd or Ctrl it adds the card to the group or takes it out. */
  const pick = (id: string, more: boolean) => setSelected(more ? (chosen.includes(id) ? chosen.filter((x) => x !== id) : [...chosen, id]) : [id])
  /** Dragging on the bare battlefield draws a box. A card lights up as soon as the box covers half of it, and stays
   *  highlighted when the box is let go. */
  const lasso = (e: PointerEvent<HTMLDivElement>) => {
    if (e.button !== 0 || e.target !== e.currentTarget) return
    const sheet = e.currentTarget
    const from = { x: e.clientX, y: e.clientY }
    let now: Rect | null = null
    // A card is caught once the box covers half of it, not on first touch: the user's reference, EDHPlay ("the drag
    // box covers most of the card"). Each card is measured as it shows: a tapped card lies turned.
    const caught = (r: Rect) =>
      [...sheet.querySelectorAll<HTMLElement>("[data-card]")]
        .filter((el) => {
          const c = (el.firstElementChild ?? el).getBoundingClientRect()
          const w = Math.min(c.right, r.x + r.w) - Math.max(c.left, r.x)
          const h = Math.min(c.bottom, r.y + r.h) - Math.max(c.top, r.y)
          return w > 0 && h > 0 && w * h >= (c.width * c.height) / 2
        })
        .map((el) => el.dataset.card!)
    const drawn = (ev: globalThis.PointerEvent) => {
      if (!now && Math.hypot(ev.clientX - from.x, ev.clientY - from.y) < 5) return
      now = { x: Math.min(from.x, ev.clientX), y: Math.min(from.y, ev.clientY), w: Math.abs(ev.clientX - from.x), h: Math.abs(ev.clientY - from.y) }
      setBox({ ...now, caught: caught(now) })
    }
    const done = () => {
      window.removeEventListener("pointermove", drawn)
      window.removeEventListener("pointerup", done)
      window.removeEventListener("pointercancel", done)
      const r = now
      if (!r) return
      setBox(null)
      // The click that ends the box must not clear what it just highlighted.
      boxed.current = true
      window.setTimeout(() => (boxed.current = false))
      setSelected(caught(r))
    }
    window.addEventListener("pointermove", drawn)
    window.addEventListener("pointerup", done)
    window.addEventListener("pointercancel", done)
  }

  const addDeck = async (id: string) => {
    try {
      const deck = toDeck(await deckApi.open(id), true)
      table.addSeat(deck.name, deck.cards)
    } catch {
      // The app can't be reached: the menu simply adds nothing.
    }
  }
  const to = (id: string, zone: ZoneName, where?: Parameters<typeof move>[2]) => () => move(group(id), zone, where)

  return (
    <ContextMenu onOpenChange={setMenuOpen}>
      <ContextMenuTrigger asChild>
        <div
          data-dragging={drag ? "" : undefined}
          className="group/mat playmat table-grid fixed inset-0 z-50 overflow-clip bg-background select-none"
          style={{ "--card-scale": settings.scale } as React.CSSProperties}
          onContextMenuCapture={(e) => {
            const el = e.target as HTMLElement
            setMenuLibrary(!!el.closest("[data-drop=library]"))
            setMenuCard(el.closest<HTMLElement>("[data-card]")?.dataset.card ?? null)
          }}
        >
          <div ref={probe} className="invisible absolute w-(--card-w)" />
          {/* The battlefield: the whole window, under everything else. When the board is bigger than the window
              (zoomed in, or a small window) it scrolls, with room at the right and the bottom to bring any card out
              from under the piles and the hand. */}
          <div className="absolute inset-0 overflow-auto">
            <div
              ref={field}
              className="relative min-h-full min-w-full"
              onClick={(e) => e.target === e.currentTarget && !boxed.current && !just.current && setSelected([])}
              onPointerDown={lasso} style={{ width: `calc(var(--card-w) * ${reach.x + 1.6} + var(--piles-w) + 2rem)`, height: `calc(3.5rem + var(--card-w) * ${reach.y + 1.8} + var(--hand-w) * 0.8)` }}>
              {mine.zones.battlefield.map((c) => (
                <div
                  key={c.id}
                  className="absolute"
                  style={{ left: `calc(var(--card-w) * ${c.x ?? 0})`, top: `calc(3.5rem + var(--card-w) * ${c.y ?? 0})` }}
                  onPointerEnter={() => setPointed(c.id)}
                  onPointerLeave={() => setPointed(null)}
                  onPointerDown={(e) => start(e, c, "battlefield")}
                >
                  <CardTile card={c} selected={lit.includes(c.id)} pointed={!drag && !box && (pointed === c.id || (menuOpen && menuCard === c.id))} lifted={carried.includes(c.id)} onClick={(e) => !just.current && (settings.click ? table.tap(group(c.id)) : pick(c.id, e.shiftKey || e.metaKey || e.ctrlKey))} onDoubleClick={() => !settings.click && table.tap(group(c.id))}>
                    {!c.faceDown && <Stats card={c} />}
                    <CounterBadges card={c} />
                  </CardTile>
                </div>
              ))}
            </div>
          </div>

          <header data-drop="none" className="absolute inset-x-0 top-0 z-40 flex h-14 items-center gap-2 overflow-x-auto border-b bg-background/75 px-4 backdrop-blur-md">
            <DropdownMenu onOpenChange={(open) => open && void deckApi.list().then((r) => setDecks(r.decks), () => setDecks([]))}>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" className="-ml-2 min-w-16 shrink gap-2 px-2 text-base font-semibold tracking-tight xl:min-w-40">
                  <span className="truncate">{mine.commander}</span>
                  <ChevronDown strokeWidth={1.5} className="text-muted-foreground" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="start" className="w-96 p-1.5">
                {game.seats.map((seat) => (
                  <DropdownMenuItem key={seat.id} className={cn(item, "justify-between")} onSelect={() => table.view(seat.id)}>
                    {game.seats.length > 1 && <span className="w-16 flex-none text-muted-foreground">{seat.player}</span>}
                    <span className={cn("min-w-0 flex-1 truncate", seat.id === mine.id && "font-medium")}>
                      {seat.commander}
                      {seat.id === game.active && game.seats.length > 1 && <span className="font-normal text-muted-foreground"> · their turn</span>}
                    </span>
                    <span className="text-muted-foreground tabular-nums">{seat.life}</span>
                  </DropdownMenuItem>
                ))}
                <DropdownMenuSeparator />
                <DropdownMenuSub>
                  <DropdownMenuSubTrigger className={item} disabled={game.seats.length >= 4}>
                    <Plus strokeWidth={1.5} />
                    Add a deck
                  </DropdownMenuSubTrigger>
                  <DropdownMenuSubContent className="max-h-80 w-64 overflow-y-auto p-1.5">
                    {decks.map((d) => (
                      <DropdownMenuItem key={d.id} className={item} onSelect={() => void addDeck(d.id)}>
                        <span className="truncate">{d.name}</span>
                      </DropdownMenuItem>
                    ))}
                    {decks.length > 0 && <DropdownMenuSeparator />}
                    <DropdownMenuItem
                      className={item}
                      onSelect={() => {
                        const deck = toDeck(sampleDeck, false)
                        table.addSeat(deck.name, deck.cards)
                      }}
                    >
                      The sample deck
                    </DropdownMenuItem>
                  </DropdownMenuSubContent>
                </DropdownMenuSub>
                <DropdownMenuItem className={item} disabled={game.seats.length < 2} onSelect={() => table.removeSeat(mine.id)}>
                  <X strokeWidth={1.5} />
                  Take this deck off the table
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
            <span className="mx-1 h-5 w-px flex-none bg-border max-sm:hidden" />
            <Life seat={mine} />
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" className="gap-1 px-3 font-normal max-xl:hidden">
                  Counters
                  <ChevronDown strokeWidth={1.5} className="text-muted-foreground" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="start" className="w-64 p-1.5">
                {SEAT_COUNTERS.map(([key, name]) => (
                  <Stepper key={key} name={name} n={mine[key]} onStep={(by) => table.seatCounter(key, by)} />
                ))}
                {others.length > 0 && <DropdownMenuSeparator />}
                {others.length > 0 && <DropdownMenuLabel className="px-3 text-xs font-normal text-muted-foreground">Commander damage taken from</DropdownMenuLabel>}
                {others.map((s) => (
                  <Stepper key={s.id} name={s.commander} n={mine.commanderDamage[s.id] ?? 0} onStep={(by) => table.commanderDamage(s.id, by)} />
                ))}
              </DropdownMenuContent>
            </DropdownMenu>
            <span className="px-2 text-sm whitespace-nowrap text-muted-foreground tabular-nums max-sm:hidden">Turn {game.turn}</span>
            <div className="ml-auto flex flex-none items-center gap-1.5">
              <QuickActions onLibrary={() => setViewing({ zone: "library" })} onRestart={() => setRestart(true)} />
              <ActionsMenu open={pinned} onTokens={() => setTokens(true)} onLog={() => setLog(true)} />
              <span className="mx-1 h-5 w-px bg-border" />
              <DropdownMenu>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <DropdownMenuTrigger asChild>
                      <Button variant="ghost" size="icon" aria-label="Settings" className="max-sm:hidden">
                        <Settings strokeWidth={1.5} />
                      </Button>
                    </DropdownMenuTrigger>
                  </TooltipTrigger>
                  <TooltipContent>Settings</TooltipContent>
                </Tooltip>
                <DropdownMenuContent align="end" className="w-64 p-1.5">
                  <DropdownMenuLabel className="px-3 text-xs font-normal text-muted-foreground">When a turn begins</DropdownMenuLabel>
                  <DropdownMenuCheckboxItem className={item} checked={settings.untap} onCheckedChange={(untap) => table.set({ untap })} onSelect={(e) => e.preventDefault()}>
                    Untap everything
                  </DropdownMenuCheckboxItem>
                  <DropdownMenuCheckboxItem className={item} checked={settings.draw} onCheckedChange={(draw) => table.set({ draw })} onSelect={(e) => e.preventDefault()}>
                    Draw a card
                  </DropdownMenuCheckboxItem>
                  <DropdownMenuSeparator />
                  <DropdownMenuCheckboxItem className={item} checked={settings.click} onCheckedChange={(click) => table.set({ click })} onSelect={(e) => e.preventDefault()}>
                    Tap with a single click
                  </DropdownMenuCheckboxItem>
                  <DropdownMenuCheckboxItem className={item} checked={settings.snap} onCheckedChange={(snap) => table.set({ snap })} onSelect={(e) => e.preventDefault()}>
                    Line dropped cards up on a grid
                  </DropdownMenuCheckboxItem>
                  <DropdownMenuSeparator />
                  <DropdownMenuLabel className="px-3 text-xs font-normal text-muted-foreground">Card size</DropdownMenuLabel>
                  <DropdownMenuRadioGroup value={String(settings.scale)} onValueChange={(v) => table.set({ scale: Number(v) })}>
                    {[
                      ["0.8", "Small"],
                      ["1", "Normal"],
                      ["1.25", "Large"],
                    ].map(([v, name]) => (
                      <DropdownMenuRadioItem key={v} value={v} className={item} onSelect={(e) => e.preventDefault()}>
                        {name}
                      </DropdownMenuRadioItem>
                    ))}
                  </DropdownMenuRadioGroup>
                </DropdownMenuContent>
              </DropdownMenu>
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button variant="ghost" size="icon" aria-label="Close" onClick={onClose}>
                    <X strokeWidth={1.5} />
                  </Button>
                </TooltipTrigger>
                <TooltipContent>Close</TooltipContent>
              </Tooltip>
            </div>
          </header>

          <Flash />
          <DrawFlight />

          {/* The piles float on the right edge and never move: Command, Library, Graveyard, Exile. In a short window
              they stand two by two (.piles in index.css). */}
          <aside className="piles pointer-events-none absolute top-14 right-3 bottom-0 z-30 *:pointer-events-auto">
            <Pile zone="command" name="Command" cards={mine.zones.command} lifted={lifted} onPoint={setPointed} onGrab={(e, c) => start(e, c, "command")} onDoubleClick={() => mine.zones.command.at(-1) && move(mine.zones.command.at(-1)!.id, "battlefield")} />
            <Pile
              zone="library"
              name="Library"
              cards={mine.zones.library}
              faceDown={!mine.topRevealed}
              lifted={lifted}
              onPoint={setPointed}
              onGrab={(e, c) => start(e, c, "library")}
              onClick={() => !just.current && table.draw()}
              hint="Click to draw (D) · Right-click for more"
              menu={<LibraryMenu kind="dropdown" seat={mine} onAsk={setAsking} onView={setViewing} />}
            />
            {(["graveyard", "exile"] as const).map((zone) => (
              <Pile
                key={zone}
                zone={zone}
                name={zone === "graveyard" ? "Graveyard" : "Exile"}
                cards={mine.zones[zone]}
                lifted={lifted}
                onPoint={setPointed}
                onGrab={(e, c) => start(e, c, zone)}
                onClick={() => !just.current && setViewing({ zone })}
                menu={
                  <>
                    <DropdownMenuItem className={item} onSelect={() => setViewing({ zone })}>
                      View all
                    </DropdownMenuItem>
                    <DropdownMenuSeparator />
                    <DropdownMenuItem className={item} disabled={!mine.zones[zone].length} onSelect={() => table.moveAll(zone, "library")}>
                      Shuffle it into the library
                    </DropdownMenuItem>
                    <DropdownMenuItem className={item} disabled={!mine.zones[zone].length} onSelect={() => table.moveAll(zone, zone === "graveyard" ? "exile" : "graveyard")}>
                      Move it all to {zone === "graveyard" ? "exile" : "the graveyard"}
                    </DropdownMenuItem>
                  </>
                }
              />
            ))}
          </aside>

          {/* The card under the pointer, large, just left of the piles. */}
          {preview && <img src={cardImage(preview.image!)} alt={preview.name} className="card-preview pointer-events-none absolute top-18 z-30 aspect-5/7 rounded-xl border object-cover" />}

          {!mine.opening && <Hand cards={mine.zones.hand} lifted={lifted} dragging={!!drag} ghost={ghost} onPoint={setPointed} onGrab={(e, c) => start(e, c, "hand")} onView={() => setViewing({ zone: "hand" })} />}
          {mine.opening && <OpeningHand key={mine.id} seat={mine} />}

          {box && <div className="pointer-events-none fixed z-30 rounded-sm border border-foreground/40 bg-foreground/5" style={{ left: box.x, top: box.y, width: box.w, height: box.h }} />}

          {/* The card being dragged: a copy that follows the pointer. */}
          {drag && (
            <div ref={setGhost} className="pointer-events-none fixed top-0 left-0 z-[60] w-(--card-w) will-change-[translate]">
              <div className="relative aspect-5/7 overflow-hidden rounded-md border bg-elevated shadow-2xl">
                {drag.card.image && !drag.card.faceDown && drag.from !== "library" ? <img src={cardImage(drag.card.image)} alt="" className="size-full object-cover" /> : <span className="absolute inset-1.5 rounded-sm border border-input" />}
              </div>
              <CardGlass glow="picked" />
              {carried.length > 1 && <span className="absolute top-1 right-1 rounded-sm border bg-card px-1.5 py-0.5 text-xs font-medium tabular-nums">{carried.length} cards</span>}
            </div>
          )}

          {viewing && <PilePanel key={JSON.stringify(viewing)} seat={mine} viewing={viewing} onClose={() => setViewing(null)} />}
          {asking && (
            <AmountDialog
              title={ASK[asking].title}
              label={ASK[asking].label}
              most={mine.zones.library.length}
              onClose={() => setAsking(null)}
              onPick={(n) => {
                if (asking === "draw") table.draw(n)
                if (asking === "graveyard") table.mill(n)
                if (asking === "exile") table.mill(n, "exile")
                if (asking === "exileDown") table.mill(n, "exile", true)
                if (asking === "top") setViewing({ zone: "library", top: n })
                if (asking === "bottom") setViewing({ zone: "library", top: n, bottom: true })
              }}
            />
          )}
          {countering && <CountersDialog cards={mine.zones.battlefield.filter((c) => countering.ids.includes(c.id))} fresh={countering.fresh} onClose={() => setCountering(null)} />}
          <TokenDialog open={tokens} onClose={() => setTokens(false)} />
          <RestartDialog open={restart} onClose={() => setRestart(false)} />
          <LogSheet open={log} onClose={() => setLog(false)} />
        </div>
      </ContextMenuTrigger>

      {/* A row may open a dialog: the menu must not take the focus back from it as it closes. */}
      <ContextMenuContent className="w-64 p-1.5" onCloseAutoFocus={(e) => e.preventDefault()}>
        {menuLibrary ? (
          <LibraryMenu kind="context" seat={mine} onAsk={setAsking} onView={setViewing} />
        ) : about && about.zone === "battlefield" ? (
          <>
            <ContextMenuItem className={item} onSelect={() => table.tap(these)}>
              {about.card.tapped ? "Untap" : "Tap"}
              {these.length > 1 && ` these ${these.length}`}
              <ContextMenuShortcut>T</ContextMenuShortcut>
            </ContextMenuItem>
            <ContextMenuItem className={item} onSelect={() => table.flip(about.card.id)}>
              {about.card.faceDown ? "Turn face up" : "Turn face down"}
            </ContextMenuItem>
            <ContextMenuSub>
              <ContextMenuSubTrigger className={item}>Counters</ContextMenuSubTrigger>
              <ContextMenuSubContent className="w-72 p-1.5">
                <ContextMenuItem className={item} onSelect={() => setCountering({ ids: these, fresh: false })}>
                  Custom counters...
                  <ContextMenuShortcut>J</ContextMenuShortcut>
                </ContextMenuItem>
                <ContextMenuItem className={item} onSelect={() => setCountering({ ids: these, fresh: true })}>
                  Add new counter
                  <ContextMenuShortcut>Shift + J</ContextMenuShortcut>
                </ContextMenuItem>
                <ContextMenuItem className={item} onSelect={() => table.counter(these, "+1/+1", 1)}>
                  Add +1/+1 counter
                  <ContextMenuShortcut>+</ContextMenuShortcut>
                </ContextMenuItem>
                <ContextMenuItem className={item} onSelect={() => table.counter(these, "-1/-1", 1)}>
                  Add -1/-1 counter
                  <ContextMenuShortcut>-</ContextMenuShortcut>
                </ContextMenuItem>
                <ContextMenuSeparator />
                <ContextMenuItem className={item} disabled={!counted} onSelect={() => table.counters(these, "up")}>
                  Increment all counters
                  <ContextMenuShortcut>Ctrl + 1</ContextMenuShortcut>
                </ContextMenuItem>
                <ContextMenuItem className={item} disabled={!counted} onSelect={() => table.counters(these, "down")}>
                  Decrement all counters
                  <ContextMenuShortcut>Ctrl + 3</ContextMenuShortcut>
                </ContextMenuItem>
                <ContextMenuItem className={item} disabled={!counted} onSelect={() => table.counters(these, "double")}>
                  Double counters
                  <ContextMenuShortcut>Ctrl + 2</ContextMenuShortcut>
                </ContextMenuItem>
                <ContextMenuSeparator />
                <ContextMenuItem className={item} disabled={!counted} onSelect={() => table.counters(these, "reset")}>
                  Reset counters
                </ContextMenuItem>
              </ContextMenuSubContent>
            </ContextMenuSub>
            <ContextMenuSub>
              <ContextMenuSubTrigger className={item}>Power/toughness</ContextMenuSubTrigger>
              <ContextMenuSubContent className="w-60 p-1.5">
                <StatSteppers card={about.card} />
                <ContextMenuSeparator />
                <ContextMenuItem className={item} onSelect={() => table.resetStats(about.card.id)}>
                  Reset power/toughness
                </ContextMenuItem>
              </ContextMenuSubContent>
            </ContextMenuSub>
            <ContextMenuItem className={item} onSelect={() => table.copy(about.card.id)}>
              Make a token copy
            </ContextMenuItem>
            <ContextMenuSeparator />
          </>
        ) : about ? (
          <>
            <ContextMenuItem className={item} onSelect={to(about.card.id, "battlefield")}>
              To the battlefield
              <ContextMenuShortcut>B</ContextMenuShortcut>
            </ContextMenuItem>
            <ContextMenuItem className={item} onSelect={to(about.card.id, "battlefield", { tapped: true })}>
              To the battlefield, tapped
            </ContextMenuItem>
            <ContextMenuItem className={item} onSelect={to(about.card.id, "battlefield", { faceDown: true })}>
              To the battlefield, face down
            </ContextMenuItem>
            <ContextMenuSeparator />
          </>
        ) : (
          <>
            <ContextMenuItem className={item} onSelect={() => table.draw()}>
              Draw a card
              <ContextMenuShortcut>D</ContextMenuShortcut>
            </ContextMenuItem>
            <ContextMenuItem className={item} onSelect={table.untapAll}>
              Untap everything
              <ContextMenuShortcut>U</ContextMenuShortcut>
            </ContextMenuItem>
            <ContextMenuItem className={item} onSelect={table.proliferate}>
              Proliferate
            </ContextMenuItem>
            <ContextMenuItem className={item} onSelect={() => setTokens(true)}>
              Make a token
            </ContextMenuItem>
            <ContextMenuSub>
              <ContextMenuSubTrigger className={item}>Everything on the battlefield</ContextMenuSubTrigger>
              <ContextMenuSubContent className="w-56 p-1.5">
                <ContextMenuItem className={item} onSelect={() => table.moveAll("battlefield", "hand")}>
                  To hand
                </ContextMenuItem>
                <ContextMenuItem className={item} onSelect={() => table.moveAll("battlefield", "graveyard")}>
                  To the graveyard
                </ContextMenuItem>
                <ContextMenuItem className={item} onSelect={() => table.moveAll("battlefield", "exile")}>
                  To exile
                </ContextMenuItem>
              </ContextMenuSubContent>
            </ContextMenuSub>
            <ContextMenuSeparator />
            <ContextMenuItem className={item} onSelect={table.shuffle}>
              Shuffle the library
              <ContextMenuShortcut>S</ContextMenuShortcut>
            </ContextMenuItem>
            <ContextMenuItem className={item} onSelect={() => setViewing({ zone: "library" })}>
              Search the library
              <ContextMenuShortcut>F</ContextMenuShortcut>
            </ContextMenuItem>
          </>
        )}
        {about && !menuLibrary && (
          <>
            {about.zone !== "hand" && (
              <ContextMenuItem className={item} onSelect={to(about.card.id, "hand")}>
                To hand
                <ContextMenuShortcut>H</ContextMenuShortcut>
              </ContextMenuItem>
            )}
            <ContextMenuItem className={item} onSelect={to(about.card.id, "library", { pos: "top" })}>
              Top of the library
              <ContextMenuShortcut>L</ContextMenuShortcut>
            </ContextMenuItem>
            <ContextMenuItem className={item} onSelect={to(about.card.id, "library", { pos: "bottom" })}>
              Bottom of the library
              <ContextMenuShortcut>⇧L</ContextMenuShortcut>
            </ContextMenuItem>
            {about.zone !== "graveyard" && (
              <ContextMenuItem className={item} onSelect={to(about.card.id, "graveyard")}>
                To the graveyard
                <ContextMenuShortcut>G</ContextMenuShortcut>
              </ContextMenuItem>
            )}
            {about.zone !== "exile" && (
              <ContextMenuItem className={item} onSelect={to(about.card.id, "exile")}>
                To exile
                <ContextMenuShortcut>E</ContextMenuShortcut>
              </ContextMenuItem>
            )}
            {about.card.commander && about.zone !== "command" && (
              <ContextMenuItem className={item} onSelect={to(about.card.id, "command")}>
                To the command zone
              </ContextMenuItem>
            )}
          </>
        )}
      </ContextMenuContent>
    </ContextMenu>
  )
}
