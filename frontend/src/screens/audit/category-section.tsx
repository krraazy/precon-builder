import type { ColumnDef } from "@tanstack/react-table"
import { ArrowRight } from "lucide-react"
import { Bar, BarChart, CartesianGrid, XAxis } from "recharts"

import { DataTable } from "@/components/data-table"
import { RangeBar } from "@/components/range-bar"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { ChartContainer, ChartTooltip, ChartTooltipContent, type ChartConfig } from "@/components/ui/chart"
import { Separator } from "@/components/ui/separator"
import { cn } from "@/lib/utils"
import type { AuditCard, Category, Finding, Metric } from "@/mocks/audit"

import { StatusWord, tone } from "./status"

const curveConfig = { cards: { label: "Cards", color: "var(--chart-1)" } } satisfies ChartConfig

const subColumns: ColumnDef<Metric>[] = [
  {
    accessorKey: "label",
    header: "Inside this number",
    meta: { grow: true },
    cell: ({ row }) => (
      <div>
        <span>{row.original.label}</span>
        {row.original.odds && <span className="block text-xs text-muted-foreground">{row.original.odds}</span>}
      </div>
    ),
  },
  { accessorKey: "value", header: "You have", meta: { numeric: true }, cell: ({ row }) => <span className="font-semibold">{row.original.value}</span> },
  { accessorKey: "aim", header: "Aim for", meta: { numeric: true }, cell: ({ row }) => <span className="whitespace-nowrap text-muted-foreground">{row.original.aim}</span> },
  { accessorKey: "status", header: "", cell: ({ row }) => <StatusWord metric={row.original} /> },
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

function FindingRow({ finding }: { finding: Finding }) {
  return (
    <div className={cn("flex flex-wrap items-center gap-x-4 gap-y-2 rounded-md px-3 py-2", finding.blocks ? "bg-fail-surface" : "bg-warn-surface")}>
      <div className="min-w-0 flex-1 basis-72">
        <p className={cn("text-sm font-medium", finding.blocks ? "text-fail" : "text-warn")}>{finding.text}</p>
        <p className="text-sm text-muted-foreground">{finding.risk}</p>
      </div>
      <div className="flex gap-2">
        <Button variant="outline" className="bg-card">
          See fixes
          <ArrowRight />
        </Button>
        <Button variant="ghost">Keep it</Button>
      </div>
    </div>
  )
}

/** One category of the audit: its number against the target, what needs a fix, where the cards sit, and the cards. */
export function CategorySection({ category }: { category: Category }) {
  const { main } = category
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
            <StatusWord metric={main} className="ml-auto" />
          </div>
          {main.number != null && main.low != null && (
            <RangeBar value={main.number} low={main.low} high={main.high} tone={tone(main.status)} className="mt-3" />
          )}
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
      {category.subs.length > 0 && (
        <>
          <Separator />
          <DataTable columns={subColumns} data={category.subs} />
        </>
      )}
      <Separator />
      <DataTable columns={cardColumns} data={category.cards} />
    </Card>
  )
}
