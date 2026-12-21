import {
  ContextMenuItem,
  ContextMenuSeparator,
  ContextMenuShortcut,
  ContextMenuSub,
  ContextMenuSubContent,
  ContextMenuSubTrigger,
} from "@/components/ui/context-menu"
import {
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuShortcut,
  DropdownMenuSub,
  DropdownMenuSubContent,
  DropdownMenuSubTrigger,
} from "@/components/ui/dropdown-menu"

import type { Asking } from "./asking"
import { useTable } from "./store"
import type { Seat } from "./types"
import type { Viewing } from "./viewer"

const item = "h-10 gap-3 px-3"

const KIT = {
  context: { Item: ContextMenuItem, Separator: ContextMenuSeparator, Shortcut: ContextMenuShortcut, Sub: ContextMenuSub, SubTrigger: ContextMenuSubTrigger, SubContent: ContextMenuSubContent },
  dropdown: { Item: DropdownMenuItem, Separator: DropdownMenuSeparator, Shortcut: DropdownMenuShortcut, Sub: DropdownMenuSub, SubTrigger: DropdownMenuSubTrigger, SubContent: DropdownMenuSubContent },
}

/** The library's menu, the same rows whether it opens from a right-click on the pile or from the pile's name. */
export function LibraryMenu({ kind, seat, onAsk, onView }: { kind: keyof typeof KIT; seat: Seat; onAsk: (what: Asking) => void; onView: (viewing: Viewing) => void }) {
  const table = useTable()
  const { Item, Separator, Shortcut, Sub, SubTrigger, SubContent } = KIT[kind]
  const library = seat.zones.library
  const none = !library.length
  return (
    <>
      <Item className={item} disabled={none} onSelect={() => table.draw()}>
        Draw card
        <Shortcut>D</Shortcut>
      </Item>
      <Item className={item} disabled={none} onSelect={() => onAsk("draw")}>
        Draw X cards
      </Item>
      <Sub>
        <SubTrigger className={item}>Move Top X Cards</SubTrigger>
        <SubContent className="w-52 p-1.5">
          <Item className={item} onSelect={() => onAsk("graveyard")}>
            Graveyard
          </Item>
          <Item className={item} onSelect={() => onAsk("exile")}>
            Exile
          </Item>
          <Item className={item} onSelect={() => onAsk("exileDown")}>
            Exile face down
          </Item>
        </SubContent>
      </Sub>
      <Separator />
      <Sub>
        <SubTrigger className={item}>View</SubTrigger>
        <SubContent className="w-60 p-1.5">
          <Item className={item} onSelect={() => onView({ zone: "library", top: 1 })}>
            Top card
          </Item>
          <Item className={item} onSelect={() => onView({ zone: "library", top: 1, bottom: true })}>
            Bottom card
          </Item>
          <Item className={item} onSelect={() => onAsk("top")}>
            Top X cards
            <Shortcut>P</Shortcut>
          </Item>
          <Item className={item} onSelect={() => onAsk("bottom")}>
            Bottom X cards
            <Shortcut>Shift + P</Shortcut>
          </Item>
          <Item className={item} onSelect={() => onView({ zone: "library" })}>
            All
            <Shortcut>V</Shortcut>
          </Item>
        </SubContent>
      </Sub>
      <Item className={item} onSelect={table.shuffle}>
        Shuffle
        <Shortcut>S</Shortcut>
      </Item>
      <Item
        className={item}
        disabled={none}
        onSelect={() => {
          const card = library[Math.floor(Math.random() * library.length)]
          table.note("Picked a card at random from the library")
          onView({ zone: "library", only: card.id })
        }}
      >
        Select Random Card
      </Item>
      <Separator />
      <Item className={item} disabled={none} onSelect={table.revealTop}>
        Reveal top card
      </Item>
      <Item
        className={item}
        disabled={none}
        onSelect={() => {
          table.note("Revealed the library")
          onView({ zone: "library" })
        }}
      >
        Reveal library
      </Item>
      <Item className={item} onSelect={table.reveal}>
        {seat.topRevealed ? "Stop playing with top revealed" : "Play with top revealed"}
      </Item>
      <Separator />
      <Sub>
        <SubTrigger className={item}>Move All To</SubTrigger>
        <SubContent className="w-52 p-1.5">
          <Item className={item} onSelect={() => table.moveAll("library", "hand")}>
            Hand
          </Item>
          <Item className={item} onSelect={() => table.moveAll("library", "graveyard")}>
            Graveyard
          </Item>
          <Item className={item} onSelect={() => table.moveAll("library", "exile")}>
            Exile
          </Item>
        </SubContent>
      </Sub>
    </>
  )
}
