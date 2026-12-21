// The game on the playtest table and everything the player can do to it. Nothing here knows the rules of Magic: each
// action only moves cards and numbers where the player says, writes a line in the log, and can be undone.
import { create } from "zustand"
import { persist } from "zustand/middleware"

import { game as sample } from "@/mocks/game"

import { RULES, shuffled, sit, table, type ReadyDeck, type TestCard } from "./deal"
import { isLand, newGameId, stats, type Game, type LogNote, type Rules, type Seat, type TableCard, type ZoneName } from "./types"

export type Settings = {
  /** Untap everything when a seat's turn begins. */
  untap: boolean
  /** Draw a card when a seat's turn begins. */
  draw: boolean
  /** One click taps a card on the battlefield; otherwise a double click does. */
  click: boolean
  /** Dropped cards line up on a quarter-card grid. */
  snap: boolean
  /** The player's own card size: multiplies --card-w. */
  scale: number
} & Rules

export type Where = { pos?: "top" | "bottom"; x?: number; y?: number; tapped?: boolean; faceDown?: boolean }
export type SeatCounter = "poison" | "energy" | "experience" | "storm" | "casts"

const HISTORY = 200
const ZONE: Record<ZoneName, string> = { library: "the library", hand: "hand", battlefield: "the battlefield", graveyard: "the graveyard", exile: "exile", command: "the command zone" }
const ZONES = Object.keys(ZONE) as ZoneName[]

type Table = {
  game: Game
  past: Game[]
  future: Game[]
  settings: Settings
  /** The last dice roll or coin flip, shown for a moment over the table. */
  flash: { id: number; text: string } | null
  /** The cards just drawn, for their flight from the library to the hand. Each draw has its own key. */
  drew: { key: number; ids: string[] } | null
  /** The new game screen is open, with these decks already in their seats (none: Player 1 still to pick). */
  setup: ReadyDeck[] | null
  /** The player has said, since the page was loaded, to go on with the saved game (or started a new one). Until then
   *  a saved game asks first. Never saved: a reload asks again. */
  resumed: boolean
  openSetup: (decks?: ReadyDeck[]) => void
  /** Back to the game on the table, as it was. */
  closeSetup: () => void
  /** Deals a new game, one seat for each deck, with the rules in the settings. */
  begin: (decks: ReadyDeck[]) => void
  resume: () => void
  undo: () => void
  redo: () => void
  set: (settings: Partial<Settings>) => void
  view: (seat: string) => void
  addSeat: (deck: string, list: TestCard[]) => void
  removeSeat: (seat: string) => void
  draw: (n?: number) => void
  nextTurn: () => void
  shuffle: () => void
  mulligan: () => void
  /** Keeps the opening hand, with these cards put on the bottom of the library first. */
  keep: (bottom: string[]) => void
  restart: () => void
  /** One card or several at once; several are one step to undo. */
  move: (ids: string | string[], zone: ZoneName, where?: Where) => void
  /** Slides cards across the battlefield by the same distance, in card widths. */
  shift: (ids: string[], dx: number, dy: number) => void
  /** Puts these library cards back on top or on the bottom, in a random order. */
  arrange: (ids: string[], pos: "top" | "bottom") => void
  reveal: () => void
  /** Shows the top card of the library once: says its name. */
  revealTop: () => void
  revealHand: () => void
  /** A line for the log with nothing moved. */
  note: (text: string) => void
  moveAll: (from: ZoneName, to: ZoneName) => void
  /** The top cards of the library to the graveyard, or to exile (face down or not). */
  mill: (n: number, to?: "graveyard" | "exile", faceDown?: boolean) => void
  /** Taps them all, or untaps them all when every one is tapped already. */
  tap: (ids: string | string[]) => void
  untapAll: () => void
  flip: (id: string) => void
  counter: (ids: string | string[], label: string, by: number) => void
  /** Every counter on these cards at once: one more, one fewer, twice as many, or none. */
  counters: (ids: string | string[], how: "up" | "down" | "double" | "reset") => void
  /** Puts exactly this list of counters on these cards. */
  setCounters: (ids: string | string[], list: { label: string; n: number }[]) => void
  proliferate: () => void
  /** Steps a creature's power, toughness or marked damage. */
  stat: (id: string, key: "power" | "toughness" | "damage", by: number) => void
  /** Back to the printed power and toughness, with no damage. */
  resetStats: (id: string) => void
  copy: (id: string) => void
  token: (name: string, stats: string) => void
  life: (by: number) => void
  setLife: (to: number) => void
  seatCounter: (key: SeatCounter, by: number) => void
  commanderDamage: (from: string, by: number) => void
  sortHand: (by?: "type" | "name" | "mv") => void
  discardRandom: () => void
  roll: (sides: number) => void
  clearLog: () => void
}

const name = (c: TableCard) => (c.faceDown ? "a face-down card" : c.name)
const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`
let made = 0
const fresh = (prefix: string) => `${prefix}-${Date.now().toString(36)}-${made++}`

/** A card as it is in any pile but the battlefield: no tap, counters, damage or place. */
const plain = (c: TableCard): TableCard => ({ id: c.id, name: c.name, typeLine: c.typeLine, image: c.image, commander: c.commander, mv: c.mv, pt: c.pt })

/** A game the player started, not the sample table that shows before there is one. Games dealt before games had a
 *  start time are known by their first seat, which was always "You". */
export const hasGame = (game: Game) => !!game.started || game.seats[0]?.player === "You"

/** The seat and pile a card is in. */
export function find(game: Game, id: string) {
  for (const seat of game.seats)
    for (const zone of ZONES) {
      const index = seat.zones[zone].findIndex((c) => c.id === id)
      if (index >= 0) return { seat, zone, index, card: seat.zones[zone][index] }
    }
  return null
}

/** A free place for a card that arrives without one: lands in a row low on the mat, the rest in a row above. */
function spot(seat: Seat, card: TableCard, snap: boolean) {
  const land = isLand(card)
  const row = seat.zones.battlefield.filter((c) => isLand(c) === land).length
  const x = 0.25 + (row % 9) * 1.15
  const y = (land ? 2.45 : 0.6) + Math.floor(row / 9) * 0.35
  return snap ? { x: Math.round(x * 4) / 4, y: Math.round(y * 4) / 4 } : { x, y }
}

/** Moves one card to a pile and answers with the line for the log (nothing when only its place changed, false when
 *  there was nothing to do). */
function relocate(game: Game, id: string, zone: ZoneName, where: Where, snap: boolean, notes: LogNote[] = []): string | false | undefined {
  const at = find(game, id)
  if (!at) return false
  const { seat, card } = at
  // Only its place on the battlefield changed: nothing to say.
  if (at.zone === "battlefield" && zone === "battlefield") {
    seat.zones.battlefield.splice(at.index, 1)
    seat.zones.battlefield.push({ ...card, x: where.x ?? card.x, y: where.y ?? card.y })
    return undefined
  }
  if (at.zone === zone && zone !== "library") return false
  seat.zones[at.zone].splice(at.index, 1)
  const said = name(card)
  // A token that leaves the battlefield is gone.
  if (card.token && zone !== "battlefield") return `${said} (token) left the battlefield`
  if (zone === "battlefield") {
    const place = where.x === undefined || where.y === undefined ? spot(seat, card, snap) : { x: where.x, y: where.y }
    seat.zones.battlefield.push({ ...card, ...place, tapped: where.tapped, faceDown: where.faceDown })
    // Each cast from the command zone costs two more the next time.
    if (at.zone === "command") seat.casts += 1
    // A face-down card keeps its name out of the log's notes too.
    if (!card.token) notes.push(where.faceDown ? { k: "play", from: at.zone } : { k: "play", card: card.name, land: isLand(card) || undefined, from: at.zone, mv: card.mv, cmd: card.commander || undefined })
    return `${where.faceDown ? "A face-down card" : card.name} to the battlefield${where.tapped ? " tapped" : ""} from ${ZONE[at.zone]}`
  }
  const bare = plain(card)
  if (at.zone === "hand" && (zone === "graveyard" || zone === "exile") && /\b(Instant|Sorcery)\b/.test(card.typeLine.split("//")[0])) notes.push({ k: "cast", card: card.name, mv: card.mv })
  // The top of a pile is the end of its list.
  if (where.pos === "bottom") seat.zones[zone].unshift(bare)
  else seat.zones[zone].push(bare)
  if (zone === "library") return `${at.zone === "battlefield" || at.zone === "graveyard" || at.zone === "exile" ? said : "A card"} to the ${where.pos === "bottom" ? "bottom" : "top"} of the library from ${ZONE[at.zone]}`
  // What goes from the library to the hand stays unseen in the log, like a draw.
  if (zone === "hand" && at.zone === "library") return "A card to hand from the library"
  return `${card.name} to ${ZONE[zone]} from ${ZONE[at.zone]}`
}

function drawCards(seat: Seat, n: number) {
  const taken = seat.zones.library.splice(Math.max(0, seat.zones.library.length - n), n).reverse()
  seat.zones.hand.push(...taken)
  return taken.length
}

export const useTable = create<Table>()(
  persist(
    (set, get) => {
      /** One step the player can undo: `step` changes a copy of the game and answers with the line for the log. */
      const act = (step: (game: Game, seat: Seat) => string | false | void | { text: string; ev: LogNote[] }) => {
        const { game, past } = get()
        const next = structuredClone(game)
        const seat = next.seats.find((s) => s.id === next.viewing) ?? next.seats[0]
        const said = step(next, seat)
        if (said === false) return
        if (typeof said === "string") next.log.push({ id: fresh("e"), turn: next.turn, seat: seat.id, text: said })
        else if (said) next.log.push({ id: fresh("e"), turn: next.turn, seat: seat.id, text: said.text, ...(said.ev.length ? { ev: said.ev } : {}) })
        set({ game: next, past: [...past.slice(-HISTORY + 1), game], future: [] })
      }
      /** A word over the table for a moment, for what the player can't see happen. */
      const say = (text: string) => set({ flash: { id: Date.now() + made++, text } })
      const fly = (seat: Seat, n: number) => n > 0 && set({ drew: { key: Date.now() + made++, ids: seat.zones.hand.slice(-n).map((c) => c.id) } })
      return {
        game: sample,
        past: [],
        future: [],
        settings: { untap: true, draw: true, click: false, snap: false, scale: 1, ...RULES },
        flash: null,
        drew: null,
        setup: null,
        resumed: false,
        openSetup: (decks = []) => set({ setup: decks }),
        closeSetup: () => set({ setup: null, resumed: true }),
        begin: (decks) => {
          const { life, mulligan } = get().settings
          set({ game: table(decks, { life, mulligan }), past: [], future: [], setup: null, resumed: true })
        },
        resume: () => set({ resumed: true }),
        undo: () => {
          const { game, past, future } = get()
          if (past.length) set({ game: past[past.length - 1], past: past.slice(0, -1), future: [game, ...future] })
        },
        redo: () => {
          const { game, past, future } = get()
          if (future.length) set({ game: future[0], past: [...past, game], future: future.slice(1) })
        },
        set: (settings) => set({ settings: { ...get().settings, ...settings } }),
        // Looking at another seat is not a move in the game: it isn't logged or undone.
        view: (seat) => set({ game: { ...get().game, viewing: seat } }),
        addSeat: (deck, list) =>
          act((game) => {
            if (game.seats.length >= 4) return false
            const id = fresh("s")
            const seat = sit(deck, list, id, `Player ${game.seats.length + 1}`, game.rules?.life ?? RULES.life)
            game.seats.push(seat)
            game.viewing = id
            return `${seat.commander} sits down`
          }),
        removeSeat: (id) =>
          act((game) => {
            if (game.seats.length < 2) return false
            const gone = game.seats.find((s) => s.id === id)
            game.seats = game.seats.filter((s) => s.id !== id)
            if (game.viewing === id) game.viewing = game.seats[0].id
            if (game.active === id) game.active = game.seats[0].id
            return gone ? `${gone.commander} leaves the table` : false
          }),
        draw: (n = 1) =>
          act((_, seat) => {
            const drew = drawCards(seat, n)
            fly(seat, drew)
            say(drew ? `Drew ${plural(drew, "card")}. ${seat.zones.hand.length} in hand.` : "The library is empty.")
            return drew ? { text: `Drew ${plural(drew, "card")}`, ev: [{ k: "draw", n: drew }] } : false
          }),
        nextTurn: () =>
          act((game) => {
            const { untap, draw } = get().settings
            const at = game.seats.findIndex((s) => s.id === game.active)
            const next = game.seats[(at + 1) % game.seats.length]
            // A turn number counts rounds of the table: it goes up when play comes back to the first seat.
            if ((at + 1) % game.seats.length === 0) game.turn += 1
            game.active = next.id
            game.viewing = next.id
            game.phase = "Untap"
            for (const s of game.seats) s.mana = { W: 0, U: 0, B: 0, R: 0, G: 0, C: 0 }
            next.storm = 0
            // Damage wears off when the turn ends.
            for (const s of game.seats) for (const c of s.zones.battlefield) c.damage = undefined
            if (untap) for (const c of next.zones.battlefield) c.tapped = false
            const drew = draw ? drawCards(next, 1) : 0
            fly(next, drew)
            game.log.push({ id: fresh("e"), turn: game.turn, seat: next.id, text: `Turn ${game.turn} begins${untap ? ", untapped" : ""}${drew ? ", drew a card" : ""}`, ev: [{ k: "turn" }] })
          }),
        shuffle: () =>
          act((_, seat) => {
            seat.zones.library = shuffled(seat.zones.library)
            say("Shuffled the library.")
            return "Shuffled the library"
          }),
        mulligan: () =>
          act((_, seat) => {
            const size = seat.zones.hand.length
            seat.zones.library = shuffled([...seat.zones.library, ...seat.zones.hand])
            seat.zones.hand = []
            drawCards(seat, 7)
            const opening = !!seat.opening
            if (opening) seat.mulligans = (seat.mulligans ?? 0) + 1
            else say("Mulligan: a new seven.")
            return { text: `Mulligan: shuffled ${plural(size, "card")} back and drew 7`, ev: [{ k: "mulligan", opening: opening || undefined }] }
          }),
        keep: (bottom) =>
          act((_, seat) => {
            if (!seat.opening) return false
            const down = seat.zones.hand.filter((c) => bottom.includes(c.id))
            seat.zones.hand = seat.zones.hand.filter((c) => !bottom.includes(c.id))
            seat.zones.library.unshift(...down)
            seat.opening = false
            return { text: `Kept ${plural(seat.zones.hand.length, "card")}${down.length ? `, ${plural(down.length, "card")} on the bottom of the library` : ""}`, ev: [{ k: "keep", n: seat.zones.hand.length, bottom: down.length }] }
          }),
        restart: () =>
          act((game) => {
            for (const seat of game.seats) {
              const all = ZONES.flatMap((z) => seat.zones[z])
                .filter((c) => !c.token)
                .map((c) => (plain(c)))
              const pile = shuffled(all.filter((c) => !c.commander))
              Object.assign(seat, { opening: true, mulligans: 0, life: game.rules?.life ?? RULES.life, poison: 0, energy: 0, experience: 0, storm: 0, casts: 0, commanderDamage: {}, mana: { W: 0, U: 0, B: 0, R: 0, G: 0, C: 0 } })
              seat.zones = { command: all.filter((c) => c.commander), hand: pile.slice(0, 7), library: pile.slice(7), battlefield: [], graveyard: [], exile: [] }
            }
            game.turn = 1
            game.active = game.seats[0].id
            game.viewing = game.seats[0].id
            game.log = []
            game.started = Date.now()
            // A restart is another game: its log is saved beside the last one, not over it.
            game.id = newGameId()
            return "New game: shuffled and drew 7"
          }),
        move: (ids, zone, where = {}) =>
          act((game) => {
            const ev: LogNote[] = []
            const said = [ids].flat().map((id) => relocate(game, id, zone, where, get().settings.snap, ev))
            const moved = said.filter((t) => t !== false)
            if (!moved.length) return false
            const text = moved.length === 1 ? moved[0] : `${plural(moved.length, "card")} to ${ZONE[zone]}`
            return text ? { text, ev } : undefined
          }),
        shift: (ids, dx, dy) =>
          act((_, seat) => {
            const snap = get().settings.snap
            const grid = (n: number) => Math.max(0, snap ? Math.round(n * 4) / 4 : Math.round(n * 100) / 100)
            for (const c of seat.zones.battlefield) if (ids.includes(c.id)) Object.assign(c, { x: grid((c.x ?? 0) + dx), y: grid((c.y ?? 0) + dy) })
          }),
        arrange: (ids, pos) =>
          act((_, seat) => {
            const cards = shuffled(seat.zones.library.filter((c) => ids.includes(c.id)))
            if (!cards.length) return false
            const rest = seat.zones.library.filter((c) => !ids.includes(c.id))
            seat.zones.library = pos === "top" ? [...rest, ...cards] : [...cards, ...rest]
            return `Put ${plural(cards.length, "card")} on the ${pos} of the library in a random order`
          }),
        reveal: () =>
          act((_, seat) => {
            seat.topRevealed = !seat.topRevealed
            return seat.topRevealed ? "Playing with the top card of the library revealed" : "The top card of the library is hidden again"
          }),
        revealTop: () => {
          const top = get().game.seats.find((x) => x.id === get().game.viewing)?.zones.library.at(-1)
          if (!top) return
          act(() => `Revealed ${top.name} from the top of the library`)
          say(`Top card: ${top.name}`)
        },
        revealHand: () =>
          act((_, seat) => {
            if (!seat.zones.hand.length) return false
            say(`Revealed the hand (${plural(seat.zones.hand.length, "card")}). The game log names them.`)
            return `Revealed the hand: ${seat.zones.hand.map((c) => c.name).join(", ")}`
          }),
        note: (text) => act(() => text),
        moveAll: (from, to) =>
          act((_, seat) => {
            const cards = seat.zones[from].filter((c) => !c.token)
            if (!cards.length) return false
            seat.zones[from] = []
            const snap = get().settings.snap
            // On the battlefield each card gets a free place of its own.
            for (const c of cards) seat.zones[to].push(to === "battlefield" ? { ...plain(c), ...spot(seat, c, snap) } : plain(c))
            if (to === "library") seat.zones.library = shuffled(seat.zones.library)
            return `${plural(cards.length, "card")} from ${ZONE[from]} ${to === "library" ? "shuffled into" : "to"} ${ZONE[to]}`
          }),
        mill: (n, to = "graveyard", faceDown) =>
          act((_, seat) => {
            const cards = seat.zones.library.splice(Math.max(0, seat.zones.library.length - n), n).reverse()
            seat.zones[to].push(...cards.map((c) => (faceDown ? { ...c, faceDown: true } : c)))
            if (!cards.length) return false
            if (faceDown) return `Exiled ${plural(cards.length, "card")} face down from the top of the library`
            return `${to === "exile" ? "Exiled from the top of the library:" : "Milled"} ${cards.map((c) => c.name).join(", ")}`
          }),
        tap: (ids) =>
          act((_, seat) => {
            const cards = seat.zones.battlefield.filter((c) => [ids].flat().includes(c.id))
            if (!cards.length) return false
            const tapped = !cards.every((c) => c.tapped)
            for (const c of cards) c.tapped = tapped
            return `${tapped ? "Tapped" : "Untapped"} ${cards.length === 1 ? name(cards[0]) : plural(cards.length, "card")}`
          }),
        untapAll: () =>
          act((_, seat) => {
            if (!seat.zones.battlefield.some((c) => c.tapped)) {
              say("Nothing is tapped.")
              return false
            }
            for (const c of seat.zones.battlefield) c.tapped = false
            return "Untapped everything"
          }),
        flip: (id) =>
          act((game) => {
            const at = find(game, id)
            if (!at || at.zone !== "battlefield") return false
            at.card.faceDown = !at.card.faceDown
            return at.card.faceDown ? "Turned a card face down" : `Turned ${at.card.name} face up`
          }),
        counter: (ids, label, by) =>
          act((_, seat) => {
            const cards = seat.zones.battlefield.filter((c) => [ids].flat().includes(c.id))
            if (!cards.length) return false
            let n = 0
            for (const c of cards) {
              n = (c.counters?.find((k) => k.label === label)?.n ?? 0) + by
              // A counter keeps its place among the card's others while it goes up and down.
              c.counters = c.counters?.some((k) => k.label === label) ? c.counters.map((k) => (k.label === label ? { label, n } : k)).filter((k) => k.n > 0) : n > 0 ? [...(c.counters ?? []), { label, n }] : c.counters
            }
            if (cards.length > 1) return `${by > 0 ? "One more" : "One fewer"} ${label} counter on ${plural(cards.length, "card")}`
            return `${name(cards[0])}: ${n > 0 ? `${label} ×${n}` : `no ${label} counters`}`
          }),
        counters: (ids, how) =>
          act((_, seat) => {
            const cards = seat.zones.battlefield.filter((c) => [ids].flat().includes(c.id) && c.counters?.length)
            if (!cards.length) return false
            for (const c of cards) c.counters = how === "reset" ? [] : c.counters!.map((k) => ({ label: k.label, n: how === "up" ? k.n + 1 : how === "down" ? k.n - 1 : k.n * 2 })).filter((k) => k.n > 0)
            const on = cards.length === 1 ? name(cards[0]) : plural(cards.length, "card")
            return { up: `One more of each counter on ${on}`, down: `One fewer of each counter on ${on}`, double: `Doubled the counters on ${on}`, reset: `Took every counter off ${on}` }[how]
          }),
        setCounters: (ids, list) =>
          act((_, seat) => {
            const cards = seat.zones.battlefield.filter((c) => [ids].flat().includes(c.id))
            if (!cards.length) return false
            for (const c of cards) c.counters = list.map((k) => ({ ...k }))
            const on = cards.length === 1 ? name(cards[0]) : plural(cards.length, "card")
            return list.length ? `${on}: ${list.map((k) => `${k.label} ×${k.n}`).join(", ")}` : `Took every counter off ${on}`
          }),
        stat: (id, key, by) =>
          act((game) => {
            const at = find(game, id)
            if (!at || at.zone !== "battlefield") return false
            const c = at.card
            const [p = 0, t = 0] = (c.pt ?? "").split("/").map((n) => parseInt(n, 10) || 0)
            // A card with no printed numbers (a land made a creature, say) starts at 0/0.
            if (c.pt === undefined) {
              c.power ??= 0
              c.toughness ??= 0
            }
            if (key === "damage") c.damage = Math.max(0, (c.damage ?? 0) + by)
            else if (key === "power") c.power = (c.power ?? p) + by
            else c.toughness = (c.toughness ?? t) + by
            const now = stats(c)!
            // Clicks in a row on the same card are one line in the log.
            const last = game.log.at(-1)
            if (last?.text.startsWith(`${name(c)} is `)) game.log.pop()
            return `${name(c)} is ${now.power}/${now.toughness}${now.damage ? ` with ${now.damage} damage` : ""}`
          }),
        resetStats: (id) =>
          act((game) => {
            const at = find(game, id)
            if (!at) return false
            if (at.card.power === undefined && at.card.toughness === undefined && !at.card.damage) return false
            Object.assign(at.card, { power: undefined, toughness: undefined, damage: undefined })
            return `${name(at.card)}: printed power and toughness again`
          }),
        proliferate: () =>
          act((_, seat) => {
            const with_ = seat.zones.battlefield.filter((c) => c.counters?.length)
            if (!with_.length && !seat.poison) {
              say("No counters to add to.")
              return false
            }
            for (const c of with_) for (const k of c.counters ?? []) k.n += 1
            if (seat.poison) seat.poison += 1
            return `Proliferate: one more of each counter on ${plural(with_.length, "card")}`
          }),
        copy: (id) =>
          act((game) => {
            const at = find(game, id)
            if (!at) return false
            const { x = 0.25, y = 0.6 } = at.card
            at.seat.zones.battlefield.push({ ...at.card, id: fresh("t"), token: true, commander: undefined, tapped: false, x: x + 0.2, y: y + 0.2 })
            return `Made a token copy of ${at.card.name}`
          }),
        token: (called, size) =>
          act((_, seat) => {
            const card: TableCard = { id: fresh("t"), name: called, typeLine: /^\d+\/\d+$/.test(size) ? "Token Creature" : "Token", image: null, token: true, pt: /^\d+\/\d+$/.test(size) ? size : undefined }
            seat.zones.battlefield.push({ ...card, ...spot(seat, card, get().settings.snap) })
            return `Made a ${card.name} token`
          }),
        life: (by) =>
          act((game, seat) => {
            seat.life += by
            // Clicks in a row are one line in the log.
            const last = game.log.at(-1)
            if (last?.seat === seat.id && last.turn === game.turn && last.text.startsWith("Life ")) game.log.pop()
            return `Life ${seat.life}`
          }),
        setLife: (to) =>
          act((_, seat) => {
            if (!Number.isFinite(to) || to === seat.life) return false
            seat.life = Math.round(to)
            return `Life ${seat.life}`
          }),
        seatCounter: (key, by) =>
          act((_, seat) => {
            const n = Math.max(0, seat[key] + by)
            if (n === seat[key]) return false
            seat[key] = n
            return `${{ poison: "Poison", energy: "Energy", experience: "Experience", storm: "Storm count", casts: "Commander casts" }[key]} ${n}`
          }),
        commanderDamage: (from, by) =>
          act((game, seat) => {
            const n = Math.max(0, (seat.commanderDamage[from] ?? 0) + by)
            seat.commanderDamage[from] = n
            return `Commander damage from ${game.seats.find((s) => s.id === from)?.commander ?? "a commander"}: ${n}`
          }),
        sortHand: (by = "type") =>
          act((_, seat) => {
            const name = (a: TableCard, b: TableCard) => a.name.localeCompare(b.name)
            seat.zones.hand.sort(by === "name" ? name : by === "mv" ? (a, b) => (a.mv ?? 0) - (b.mv ?? 0) || name(a, b) : (a, b) => Number(isLand(b)) - Number(isLand(a)) || name(a, b))
          }),
        discardRandom: () =>
          act((_, seat) => {
            if (!seat.zones.hand.length) return false
            const [card] = seat.zones.hand.splice(Math.floor(Math.random() * seat.zones.hand.length), 1)
            seat.zones.graveyard.push(card)
            return `Discarded ${card.name} at random`
          }),
        roll: (sides) => {
          const n = 1 + Math.floor(Math.random() * sides)
          const text = sides === 2 ? `Coin: ${n === 1 ? "heads" : "tails"}` : `D${sides}: ${n}`
          act(() => text)
          say(text)
        },
        clearLog: () =>
          act((game) => {
            game.log = []
          }),
      }
    },
    // The game stays on the table when the page is loaded again. Undo steps are not kept.
    { name: "one-shot-playtest", partialize: (s) => ({ game: s.game, settings: s.settings }), merge: (kept, now) => ({ ...now, ...(kept as Partial<Table>), settings: { ...now.settings, ...(kept as Partial<Table>)?.settings } }) },
  ),
)
