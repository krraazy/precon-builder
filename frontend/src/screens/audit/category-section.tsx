import { useMemo } from "react"

import type { ColumnDef } from "@tanstack/react-table"
import { ArrowRight, Check, ChevronDown } from "lucide-react"
import { Bar, BarChart, CartesianGrid, XAxis } from "recharts"

import { DataTable } from "@/components/data-table"
import { MeterBar, meterScore } from "@/components/meter-bar"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuTrigger } from "@/components/ui/dropdown-menu"
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible"
import { ChartContainer, ChartTooltip, ChartTooltipContent, type ChartConfig } from "@/components/ui/chart"
import { Separator } from "@/components/ui/separator"
import { cn } from "@/lib/utils"
import type { AuditCard, Category, Finding, Status } from "@/mocks/audit"

import { useAudit } from "./audit-context"
import { StatusWord, tone } from "./status"

const curveConfig = { cards: { label: "Cards", color: "var(--chart-1)" } } satisfies ChartConfig

type SubRow = { key: string; label: string; value: string; aim: string; status: Status; said: string; odds: string; why: string[]; note: string }

const subColumns: ColumnDef<SubRow>[] = [
  {
    accessorKey: "label",
    header: "Inside this number",
    meta: { grow: true },
    cell: ({ row }) => (
      <div>
        <span>{row.original.label}</span>
        {[row.original.odds, row.original.note, row.original.why.length ? `Target from: ${row.original.why.join(", ").toLowerCase()}` : ""]
          .filter(Boolean)
          .map((line) => (
            <span key={line} className="block text-xs text-muted-foreground">
              {line}
            </span>
          ))}
      </div>
    ),
  },
  { accessorKey: "value", header: "You have", meta: { numeric: true }, cell: ({ row }) => <span className="font-semibold">{row.original.value}</span> },
  { accessorKey: "aim", header: "Aim for", meta: { numeric: true }, cell: ({ row }) => <span className="whitespace-nowrap text-muted-foreground">{row.original.aim}</span> },
  {
    accessorKey: "status",
    header: "",
    cell: ({ row }) => (
      <MeterBar score={meterScore(row.original.value, row.original.aim, row.original.status)} status={row.original.status} label={row.original.said} className="w-28" />
    ),
  },
]

const cardColumns: ColumnDef<AuditCard>[] = [
  {
    accessorKey: "name",
    header: "Card",
    cell: ({ row }) => (
      <span className="font-medium whitespace-nowrap">
        {row.original.qty > 1 && <span className="mr-2 font-normal text-muted-foreground">{row.original.qty}</span>}
        {row.original.name}
      </span>
    ),
  },
  { accessorKey: "counts", header: "Counts here because it", meta: { grow: true }, cell: ({ row }) => <span className="text-muted-foreground">{row.original.counts}</span> },
  {
    accessorKey: "tags",
    header: "Core Engine tags",
    cell: ({ row }) => (
      <span className="flex flex-wrap justify-start gap-1.5">
        {row.original.tags.map((tag) => (
          <Badge key={tag} variant="secondary" className="font-normal">
            {tag}
          </Badge>
        ))}
        {row.original.unsure && (
          <Badge variant="outline" className="border-transparent bg-warn-surface font-normal text-warn">
            Confirm
          </Badge>
        )}
      </span>
    ),
  },
  { accessorKey: "mv", header: "MV", meta: { numeric: true }, cell: ({ row }) => (row.original.type === "Land" ? "" : row.original.mv) },
]

const REASONS = ["It fits the flavor", "I love this card", "My table is fine with it"]

/** One thing the audit found, with its two answers: fix it with a swap, or keep it on purpose. */
export function FindingRow({ finding }: { finding: Finding }) {
  const { live, busy, fix, keep } = useAudit()
  if (finding.kept) {
    return (
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2 rounded-md border px-3 py-2">
        <div className="min-w-0 flex-1 basis-72">
          <p className="flex items-center gap-2 text-sm font-medium">
            <Check className="size-4 text-muted-foreground" />
            {finding.text}
          </p>
          <p className="text-sm text-muted-foreground">It stops counting against the deck, and comes back if the number gets worse.</p>
        </div>
        <Button variant="ghost" disabled={!live || busy} onClick={() => void keep(finding.key, false)}>
          Stop keeping it
        </Button>
      </div>
    )
  }
  return (
    <div className={cn("flex flex-wrap items-center gap-x-4 gap-y-2 rounded-md px-3 py-2", finding.blocks ? "bg-fail-surface" : "bg-warn-surface")}>
      <div className="min-w-0 flex-1 basis-72">
        <p className={cn("text-sm font-medium", finding.blocks ? "text-fail" : "text-warn")}>{finding.text}</p>
        <p className="text-sm text-muted-foreground">{finding.risk}</p>
      </div>
      <div className="flex gap-2">
        {finding.canFix !== false && (
          <Button variant="outline" className="bg-card" disabled={!live || busy} onClick={() => fix(finding.key)}>
            See fixes
            <ArrowRight />
          </Button>
        )}
        {finding.canKeep !== false && (
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" disabled={!live || busy}>
                Keep it
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-56">
              <DropdownMenuLabel>Why keep it?</DropdownMenuLabel>
              {REASONS.map((reason) => (
                <DropdownMenuItem key={reason} className="h-10" onSelect={() => void keep(finding.key, true, reason)}>
                  {reason}
                </DropdownMenuItem>
              ))}
            </DropdownMenuContent>
          </DropdownMenu>
        )}
      </div>
    </div>
  )
}

/** One category of the audit: its number against the target, what needs a fix, where the cards sit, and the cards. */
export function CategorySection({ category }: { category: Category }) {
  const { main } = category
  const { detail: auditDetail } = useAudit()
  const about = auditDetail.detail[main.key]
  // Stable for the table: the numbers inside this one, then the ones that only live in a mana value spread. A reason
  // the whole category already states isn't repeated on every row.
  const rows = useMemo<SubRow[]>(() => {
    const shared = auditDetail.detail[category.main.key]?.why ?? []
    return [
      ...category.subs.map((sub) => ({ ...sub, why: auditDetail.detail[sub.key]?.why ?? [], note: auditDetail.detail[sub.key]?.note ?? "" })),
      ...(auditDetail.also[category.key] ?? []).filter((extra) => !category.subs.some((sub) => sub.key === extra.key)),
    ].map((row) => ({ ...row, why: row.why.filter((reason) => !shared.includes(reason)) }))
  }, [category, auditDetail])
  const count = category.cards.reduce((sum, card) => sum + card.qty, 0)
  return (
    <Card id={`audit-${category.key}`} className="scroll-mt-36 gap-0 py-0">
      <CardContent className="grid gap-6 p-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
        <div>
          <h2 className="text-base font-semibold tracking-tight">{category.title}</h2>
          <p className="text-sm text-muted-foreground">{category.about}</p>
          <div className="mt-4 flex items-baseline gap-3">
            <span className={cn("text-3xl font-semibold tracking-tight", tone(main.status) === "fail" && "text-fail", tone(main.status) === "warn" && "text-warn")}>
              {main.value}
            </span>
            <span className="text-sm text-muted-foreground">aim for {main.aim}</span>
            {main.status !== "ok" && <StatusWord metric={main} className="ml-auto" />}
          </div>
          <MeterBar score={meterScore(main.value, main.aim, main.status)} status={main.status} label={main.said} className="mt-3 h-3" />
          <dl className="mt-4 flex flex-col gap-1 text-xs text-muted-foreground">
            {about?.why.length > 0 && (
              <div className="flex gap-2">
                <dt className="shrink-0">Target from</dt>
                <dd className="text-foreground/80">{about.why.join(" · ")}</dd>
              </div>
            )}
            {(about?.odds || main.odds) && (
              <div className="flex gap-2">
                <dt className="shrink-0">Odds</dt>
                <dd className="text-foreground/80">{about?.odds || main.odds}</dd>
              </div>
            )}
          </dl>
        </div>
        {category.byMv.length > 0 && (
          <div>
            <p className="text-sm font-medium">Where they sit on your curve</p>
            <p className="text-sm text-muted-foreground">{category.mvTarget || "No target by mana value."}</p>
            <ChartContainer config={curveConfig} className="mt-2 aspect-auto h-24 w-full">
              <BarChart data={category.byMv} margin={{ top: 4, right: 0, bottom: 0, left: 0 }}>
                <CartesianGrid vertical={false} />
                <XAxis dataKey="mv" tickLine={false} axisLine={false} tickMargin={6} />
                <ChartTooltip cursor={false} content={<ChartTooltipContent />} />
                <Bar dataKey="cards" fill="var(--color-cards)" radius={2} maxBarSize={40} />
              </BarChart>
            </ChartContainer>
            {about?.zones.length > 0 && (
              <ul className="mt-2 flex flex-col gap-1 text-sm">
                {about.zones.map((zone) => (
                  <li key={zone.span} className="flex items-baseline gap-3">
                    <span className="flex-1 text-muted-foreground">{zone.span}</span>
                    <span className={cn("font-semibold", tone(zone.status) === "fail" && "text-fail", tone(zone.status) === "warn" && "text-warn")}>{zone.have}</span>
                    <span className="w-24 text-right text-xs text-muted-foreground">aim {zone.aim}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </CardContent>
      {category.findings.length > 0 && (
        <CardContent className="flex flex-col gap-2 px-5 pb-5">
          {category.findings.map((finding) => (
            <FindingRow key={finding.key} finding={finding} />
          ))}
        </CardContent>
      )}
      {rows.length > 0 && (
        <>
          <Separator />
          <DataTable columns={subColumns} data={rows} />
        </>
      )}
      <Separator />
      <Collapsible>
        <CollapsibleTrigger asChild>
          <Button variant="ghost" className="group h-11 w-full justify-between rounded-none px-5 font-normal last:rounded-b-xl">
            <span>
              <span className="font-medium">Cards counted here</span>
              <span className="ml-2 text-muted-foreground">{count}</span>
            </span>
            <ChevronDown className="text-muted-foreground transition-transform group-data-[state=open]:rotate-180" />
          </Button>
        </CollapsibleTrigger>
        <CollapsibleContent>
          <Separator />
          <DataTable columns={cardColumns} data={category.cards} />
        </CollapsibleContent>
      </Collapsible>
    </Card>
  )
}
