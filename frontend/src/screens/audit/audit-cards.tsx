import { flexRender, getCoreRowModel, getFilteredRowModel, getSortedRowModel, useReactTable, type ColumnDef, type SortingState } from "@tanstack/react-table"
import { ArrowDown, ArrowUp, ListFilter } from "lucide-react"
import { useMemo, useState } from "react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { InputGroup, InputGroupAddon, InputGroupInput } from "@/components/ui/input-group"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from "@/components/ui/sheet"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { proxied } from "@/api/client"
import { cardImage } from "@/lib/card-image"
import { cn } from "@/lib/utils"
import type { ListedCard } from "@/mocks/audit"
import { manaText, price } from "@/screens/deck-builder/format"

import { useAudit } from "./audit-context"

const ANY = "any"
const NONE = "none"
const UNSURE = "unsure"

const columns: ColumnDef<ListedCard>[] = [
  {
    accessorKey: "name",
    header: "Card",
    cell: ({ row }) => (
      <span className="flex min-w-0 items-center gap-2">
        <span className="w-5 shrink-0 text-right text-muted-foreground">{row.original.qty}</span>
        <span className="truncate font-medium">{row.original.name}</span>
        {row.original.commander && (
          <Badge variant="secondary" className="font-normal">
            Commander
          </Badge>
        )}
      </span>
    ),
  },
  {
    id: "jobs",
    header: "The audit counts it as",
    enableSorting: false,
    cell: ({ row }) =>
      row.original.jobs.length ? (
        <span className="flex flex-wrap gap-1.5">
          {row.original.jobs.map((job) => (
            <Badge key={job.key} variant={job.sure ? "secondary" : "outline"} className={cn("font-normal", !job.sure && "border-transparent bg-warn-surface text-warn")}>
              {job.label}
              {!job.sure && "?"}
            </Badge>
          ))}
        </span>
      ) : (
        <span className="text-muted-foreground">{row.original.type === "Land" ? "A land" : "Nothing yet"}</span>
      ),
  },
  { accessorKey: "type", header: "Type", cell: ({ row }) => <span className="text-muted-foreground">{row.original.type}</span> },
  { accessorKey: "mv", header: "MV", meta: { numeric: true }, cell: ({ row }) => (row.original.type === "Land" ? "" : row.original.mv) },
  { accessorKey: "price", header: "Price", meta: { numeric: true }, sortUndefined: "last", cell: ({ row }) => price(row.original.price) },
]

const isNumeric = (meta: unknown) => (meta as { numeric?: boolean } | undefined)?.numeric === true

/** One card, with every job the audit gave it and why. The player can overrule any of them: the answer is kept for
 *  every later audit. */
function CardSheet({ card, onClose }: { card: ListedCard | null; onClose: () => void }) {
  const { audit, live, busy, answer } = useAudit()
  const [adding, setAdding] = useState("")
  const free = card ? audit.jobs.filter(([key]) => !card.jobs.some((job) => job.key === key)) : []
  return (
    <Sheet open={!!card} onOpenChange={(open) => !open && onClose()}>
      <SheetContent className="w-full gap-0 overflow-y-auto sm:max-w-md">
        {card && (
          <>
            <SheetHeader className="p-5">
              <SheetTitle>{card.name}</SheetTitle>
              <SheetDescription>
                {card.typeLine}
                {card.cost && ` · ${manaText(card.cost)}`}
              </SheetDescription>
            </SheetHeader>
            <div className="flex flex-col gap-5 px-5 pb-5">
              {card.image && <img src={cardImage(live ? proxied(card.image) : card.image)} alt="" className="mx-auto block aspect-[5/7] w-full max-w-52 rounded-md border object-cover" />}
              {card.text && <p className="text-sm leading-5 whitespace-pre-line text-muted-foreground">{card.text}</p>}
              <div>
                <p className="text-sm font-medium">What the audit counts it as</p>
                <p className="text-sm text-muted-foreground">Say so when a call is wrong. Your answer is kept for every later audit.</p>
                <ul className="mt-3 flex flex-col gap-2">
                  {card.jobs.length === 0 && <li className="text-sm text-muted-foreground">{card.type === "Land" ? "A land, and nothing else." : "Nothing yet."}</li>}
                  {card.jobs.map((job) => (
                    <li key={job.key} className={cn("flex items-center gap-3 rounded-md px-3 py-2", job.sure ? "border" : "bg-warn-surface")}>
                      <div className="min-w-0 flex-1">
                        <p className="text-sm font-medium">
                          {job.label}
                          {!job.sure && <span className="font-normal text-warn"> · not sure</span>}
                        </p>
                        <p className="text-sm text-muted-foreground">{job.why}</p>
                      </div>
                      {!job.sure && (
                        <Button variant="outline" className="bg-card" disabled={!live || busy} onClick={() => void answer(card.name, job.key, true)}>
                          Yes
                        </Button>
                      )}
                      <Button variant={job.sure ? "ghost" : "outline"} className={cn(!job.sure && "bg-card")} disabled={!live || busy} onClick={() => void answer(card.name, job.key, false)}>
                        {job.sure ? "It isn't" : "No"}
                      </Button>
                    </li>
                  ))}
                </ul>
              </div>
              {free.length > 0 && (
                <div className="flex flex-col gap-2">
                  <p className="text-sm font-medium">It does a job the audit missed</p>
                  <div className="flex gap-2">
                    <Select value={adding} onValueChange={setAdding} disabled={!live}>
                      <SelectTrigger className="h-10 min-w-0 flex-1" aria-label="A job the audit missed">
                        <SelectValue placeholder="Pick the job" />
                      </SelectTrigger>
                      <SelectContent>
                        {free.map(([key, label]) => (
                          <SelectItem key={key} value={key}>
                            {label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    <Button
                      variant="outline"
                      disabled={!live || busy || !adding}
                      onClick={() => {
                        void answer(card.name, adding, true)
                        setAdding("")
                      }}
                    >
                      Count it
                    </Button>
                  </div>
                </div>
              )}
            </div>
          </>
        )}
      </SheetContent>
    </Sheet>
  )
}

/** Every card of the audited deck with what the audit counts it as. These are the Core Engine's tags: they show
 *  here in the audit, never in the builder. */
export function AuditCards() {
  const { audit } = useAudit()
  const [text, setText] = useState("")
  const [job, setJob] = useState(ANY)
  const [sorting, setSorting] = useState<SortingState>([])
  const [picked, setPicked] = useState("")

  const labels = useMemo(() => [...new Map(audit.cards.flatMap((card) => card.jobs.map((j): [string, string] => [j.key, j.label]))).entries()].sort((a, b) => a[1].localeCompare(b[1])), [audit.cards])
  const data = useMemo(
    () =>
      audit.cards.filter(
        (card) =>
          card.name.toLowerCase().includes(text.toLowerCase()) &&
          (job === ANY || (job === NONE ? card.jobs.length === 0 && card.type !== "Land" : job === UNSURE ? card.jobs.some((j) => !j.sure) : card.jobs.some((j) => j.key === job))),
      ),
    [audit.cards, text, job],
  )
  const table = useReactTable({ data, columns, state: { sorting }, onSortingChange: setSorting, getCoreRowModel: getCoreRowModel(), getFilteredRowModel: getFilteredRowModel(), getSortedRowModel: getSortedRowModel() })
  const count = data.reduce((sum, card) => sum + card.qty, 0)

  return (
    <>
      <div className="flex flex-wrap items-center gap-2">
        <InputGroup className="w-full sm:w-64">
          <InputGroupAddon>
            <ListFilter />
          </InputGroupAddon>
          <InputGroupInput placeholder="Filter by name" aria-label="Filter by name" value={text} onChange={(e) => setText(e.target.value)} />
        </InputGroup>
        <Select value={job} onValueChange={setJob}>
          <SelectTrigger className="w-72" aria-label="Counted as">
            <span className="text-muted-foreground">Counted as</span>
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ANY}>Anything</SelectItem>
            <SelectItem value={UNSURE}>Not sure yet</SelectItem>
            <SelectItem value={NONE}>Nothing yet</SelectItem>
            {labels.map(([key, label]) => (
              <SelectItem key={key} value={key}>
                {label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <p className="ml-auto text-sm text-muted-foreground">
          {count} {count === 1 ? "card" : "cards"}
        </p>
      </div>
      <Card className="gap-0 overflow-hidden py-0">
        <Table>
          <TableHeader>
            {table.getHeaderGroups().map((group) => (
              <TableRow key={group.id} className="hover:bg-transparent">
                {group.headers.map((header) => {
                  const sorted = header.column.getIsSorted()
                  return (
                    <TableHead key={header.id} className={cn("px-1 text-xs text-muted-foreground", isNumeric(header.column.columnDef.meta) && "text-right", header.column.id === "type" && "hidden lg:table-cell")}>
                      {header.column.getCanSort() ? (
                        <Button variant="ghost" size="sm" className="h-8 px-2 text-xs font-medium text-muted-foreground" onClick={header.column.getToggleSortingHandler()}>
                          {flexRender(header.column.columnDef.header, header.getContext())}
                          {sorted === "asc" ? <ArrowUp /> : sorted === "desc" ? <ArrowDown /> : null}
                        </Button>
                      ) : (
                        <span className="px-2">{flexRender(header.column.columnDef.header, header.getContext())}</span>
                      )}
                    </TableHead>
                  )
                })}
              </TableRow>
            ))}
          </TableHeader>
          <TableBody>
            {table.getRowModel().rows.length === 0 && (
              <TableRow className="hover:bg-transparent">
                <TableCell colSpan={columns.length} className="h-24 text-center text-muted-foreground">
                  No cards match that.
                </TableCell>
              </TableRow>
            )}
            {table.getRowModel().rows.map((row) => (
              <TableRow
                key={row.id}
                tabIndex={0}
                className="cursor-pointer outline-none hover:bg-elevated/60 focus-visible:bg-elevated"
                onClick={() => setPicked(row.original.name)}
                onKeyDown={(e) => e.key === "Enter" && setPicked(row.original.name)}
              >
                {row.getVisibleCells().map((cell) => (
                  <TableCell
                    key={cell.id}
                    className={cn("h-10 px-3 py-1.5", cell.column.id === "name" && "max-w-0 w-2/5", cell.column.id === "jobs" && "whitespace-normal", isNumeric(cell.column.columnDef.meta) && "text-right", cell.column.id === "type" && "hidden lg:table-cell")}
                  >
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </TableCell>
                ))}
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Card>
      <CardSheet card={audit.cards.find((card) => card.name === picked) ?? null} onClose={() => setPicked("")} />
    </>
  )
}
