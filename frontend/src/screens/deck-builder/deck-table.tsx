import {
  flexRender,
  getCoreRowModel,
  getExpandedRowModel,
  getFilteredRowModel,
  getGroupedRowModel,
  useReactTable,
  type ColumnDef,
} from "@tanstack/react-table"
import { useMemo } from "react"

import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { cardImage } from "@/lib/card-image"
import { cn } from "@/lib/utils"

import { manaText, price } from "./format"
import { FLAGS, type DeckCard } from "./view"

export type GroupBy = "type" | "mv" | "tag"

/** The pile beside the deck: always the last group, whatever the deck is grouped by. */
const CONSIDERING = "Considering"
const TYPE_ORDER = ["Creature", "Planeswalker", "Battle", "Instant", "Sorcery", "Artifact", "Enchantment", "Land", "Other"]

const groupKey = (card: DeckCard, by: GroupBy) => {
  if (card.commander) return "Commander"
  if (card.considering) return CONSIDERING
  if (by === "type") return card.type
  if (by === "tag") return card.tags[0] ?? "No tag"
  return card.type === "Land" ? "Lands" : `Mana value ${Math.min(card.mv, 7)}${card.mv >= 7 ? "+" : ""}`
}

const groupRank = (key: string, by: GroupBy) => {
  if (key === "Commander") return -1
  if (key === CONSIDERING) return 200
  const i = (by === "type" ? TYPE_ORDER : []).indexOf(key)
  return i < 0 ? (key === "Lands" || key === "No tag" ? 99 : 50) : i
}

const columns: ColumnDef<DeckCard>[] = [
  {
    accessorKey: "name",
    header: "Card",
    cell: ({ row }) => (
      <span className="flex min-w-0 items-center gap-2">
        <span className="w-5 shrink-0 text-right text-muted-foreground">{row.original.qty}</span>
        <span className={cn("truncate font-medium", row.original.considering && "text-muted-foreground")}>{row.original.name}</span>
        {row.original.flags.length > 0 && (
          <span className="size-2 shrink-0 rounded-full bg-warn" role="img" aria-label={row.original.flags.map((f) => FLAGS[f] ?? f).join(". ")} title={row.original.flags.map((f) => FLAGS[f] ?? f).join(". ")} />
        )}
        {row.original.tags.length > 0 && <span className="hidden shrink-0 truncate text-xs text-muted-foreground lg:inline">{row.original.tags.join(", ")}</span>}
      </span>
    ),
  },
  {
    accessorKey: "manaCost",
    header: "Cost",
    cell: ({ row }) => <span className="text-muted-foreground">{manaText(row.original.manaCost)}</span>,
  },
  { accessorKey: "type", header: "Type", cell: ({ row }) => <span className="text-muted-foreground">{row.original.type}</span> },
  { accessorKey: "mv", header: "MV", meta: { numeric: true }, cell: ({ row }) => (row.original.type === "Land" ? "" : row.original.mv) },
  { accessorKey: "price", header: "Price", meta: { numeric: true }, cell: ({ row }) => price(row.original.price) },
  { id: "group", accessorFn: (card) => card.type },
]

const GROUPING = ["group"]
const HIDDEN = { group: false }

const isNumeric = (meta: unknown) => (meta as { numeric?: boolean } | undefined)?.numeric === true
const hideOnNarrow = (id: string) => (id === "type" || id === "manaCost" ? "hidden 2xl:table-cell" : "")

export function DeckTable({
  cards,
  groupBy,
  filter,
  compact,
  selected,
  onSelect,
}: {
  cards: DeckCard[]
  groupBy: GroupBy
  filter: string
  compact: boolean
  selected: string
  onSelect: (name: string) => void
}) {
  // Groups appear in the order their first card does, so sort the cards into that order up front.
  const data = useMemo(
    () =>
      [...cards].sort(
        (a, b) =>
          groupRank(groupKey(a, groupBy), groupBy) - groupRank(groupKey(b, groupBy), groupBy) ||
          groupKey(a, groupBy).localeCompare(groupKey(b, groupBy)) ||
          a.mv - b.mv ||
          a.name.localeCompare(b.name),
      ),
    [cards, groupBy],
  )
  const cols = useMemo(
    () => columns.map((c) => (c.id === "group" ? { ...c, accessorFn: (card: DeckCard) => groupKey(card, groupBy) } : c)),
    [groupBy],
  )

  const table = useReactTable({
    data,
    columns: cols,
    state: { grouping: GROUPING, expanded: true, globalFilter: filter, columnVisibility: HIDDEN },
    // The state objects above must keep their identity between renders, and the table must not reset
    // "expanded" itself: either one makes TanStack re-render forever.
    autoResetExpanded: false,
    autoResetPageIndex: false,
    globalFilterFn: (row, _id, value: string) => row.original.name.toLowerCase().includes(value.toLowerCase()),
    getCoreRowModel: getCoreRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getGroupedRowModel: getGroupedRowModel(),
    getExpandedRowModel: getExpandedRowModel(),
  })

  const visible = table.getVisibleLeafColumns()
  const rows = table.getRowModel().rows

  return (
    <div className="overflow-hidden rounded-xl border bg-card">
      <Table>
        <TableHeader>
          {table.getHeaderGroups().map((group) => (
            <TableRow key={group.id} className="hover:bg-transparent">
              {group.headers.map((header) => (
                <TableHead
                  key={header.id}
                  className={cn(
                    "px-3 text-xs text-muted-foreground",
                    isNumeric(header.column.columnDef.meta) && "text-right",
                    hideOnNarrow(header.column.id),
                  )}
                >
                  {flexRender(header.column.columnDef.header, header.getContext())}
                </TableHead>
              ))}
            </TableRow>
          ))}
        </TableHeader>
        <TableBody>
          {rows.length === 0 && (
            <TableRow className="hover:bg-transparent">
              <TableCell colSpan={visible.length} className="h-24 text-center text-muted-foreground">
                {cards.length ? "No cards match that filter." : "No cards yet. Search for a card above to add the first one."}
              </TableCell>
            </TableRow>
          )}
          {rows.map((row) =>
            row.getIsGrouped() ? (
              <TableRow key={row.id} className="bg-background hover:bg-background">
                <TableCell colSpan={visible.length} className="h-10 px-3">
                  <span className="text-sm font-medium">{String(row.groupingValue)}</span>
                  <span className="ml-2 text-sm text-muted-foreground">
                    {row.subRows.reduce((n, r) => n + (r.original.qty), 0)}
                  </span>
                  {row.groupingValue === CONSIDERING && <span className="ml-3 text-xs text-muted-foreground">Beside the deck: not counted, not audited</span>}
                </TableCell>
              </TableRow>
            ) : (
              <TableRow
                key={row.id}
                data-state={row.original.name === selected ? "selected" : undefined}
                className="cursor-pointer hover:bg-elevated/60 data-[state=selected]:bg-elevated"
                onClick={() => onSelect(row.original.name)}
              >
                {row.getVisibleCells().map((cell) => (
                  <TableCell
                    key={cell.id}
                    className={cn(
                      "px-3",
                      compact ? "h-8 py-0" : "h-10 py-0",
                      cell.column.id === "name" && "max-w-0 w-full",
                      isNumeric(cell.column.columnDef.meta) && "text-right",
                      hideOnNarrow(cell.column.id),
                    )}
                  >
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </TableCell>
                ))}
              </TableRow>
            ),
          )}
        </TableBody>
      </Table>
    </div>
  )
}

/** Image grid: the same groups, drawn as card images. */
export function DeckGrid({
  cards,
  groupBy,
  filter,
  selected,
  onSelect,
}: {
  cards: DeckCard[]
  groupBy: GroupBy
  filter: string
  selected: string
  onSelect: (name: string) => void
}) {
  const groups = useMemo(() => {
    const out = new Map<string, DeckCard[]>()
    for (const card of cards) {
      if (!card.name.toLowerCase().includes(filter.toLowerCase())) continue
      const key = groupKey(card, groupBy)
      out.set(key, [...(out.get(key) ?? []), card])
    }
    for (const list of out.values()) list.sort((a, b) => a.mv - b.mv || a.name.localeCompare(b.name))
    return [...out.entries()].sort(
      ([a], [b]) => groupRank(a, groupBy) - groupRank(b, groupBy) || a.localeCompare(b),
    )
  }, [cards, groupBy, filter])

  return (
    <div className="flex flex-col gap-6">
      {groups.map(([key, list]) => (
        <section key={key}>
          <h3 className="mb-3 text-sm font-medium">
            {key}
            <span className="ml-2 font-normal text-muted-foreground">{list.reduce((n, c) => n + (c.qty), 0)}</span>
            {key === CONSIDERING && <span className="ml-3 text-xs font-normal text-muted-foreground">Beside the deck: not counted, not audited</span>}
          </h3>
          <div className="grid grid-cols-[repeat(auto-fill,minmax(132px,1fr))] gap-3">
            {list.map((card) => (
              <button
                key={card.name}
                type="button"
                onClick={() => onSelect(card.name)}
                aria-label={card.name}
                aria-pressed={card.name === selected}
                className={cn(
                  "relative overflow-hidden rounded-md border outline-none focus-visible:ring-2 focus-visible:ring-ring",
                  card.name === selected ? "border-foreground" : "hover:border-input",
                )}
              >
                {card.image && <img src={cardImage(card.image)} alt="" loading="lazy" className="block aspect-[5/7] w-full object-cover" />}
                {card.qty > 1 && (
                  <span className="absolute top-1.5 right-1.5 rounded-sm bg-background px-1.5 text-xs font-medium">
                    ×{card.qty}
                  </span>
                )}
              </button>
            ))}
          </div>
        </section>
      ))}
    </div>
  )
}
