import { Bar, BarChart, CartesianGrid, XAxis } from "recharts"

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { ChartContainer, ChartTooltip, ChartTooltipContent, type ChartConfig } from "@/components/ui/chart"
import { Separator } from "@/components/ui/separator"
import { cn } from "@/lib/utils"
import type { Comparison, CurveRow } from "@/mocks/deck"

import { range } from "./format"

const curveConfig = {
  deck: { label: "This deck", color: "var(--chart-1)" },
  precon: { label: "Wizards precon", color: "var(--chart-4)" },
} satisfies ChartConfig

/** Where the deck's number sits against the precon range: a band for the range, a tick for the deck. */
function RangeBar({ row }: { row: Comparison }) {
  const span = Math.max(row.high - row.low, row.high * 0.05, 0.1)
  const min = Math.min(row.low, row.value) - span
  const max = Math.max(row.high, row.value) + span
  const at = (n: number) => `${((n - min) / (max - min)) * 100}%`
  return (
    <div className="relative mt-2 h-1.5 rounded-sm bg-elevated">
      <div className="absolute inset-y-0 rounded-sm bg-muted-foreground/40" style={{ left: at(row.low), right: `calc(100% - ${at(row.high)})` }} />
      <div
        className={cn("absolute -inset-y-1 w-0.5 rounded-sm", row.flag === "ok" ? "bg-foreground" : "bg-warn")}
        style={{ left: at(row.value) }}
      />
    </div>
  )
}

export function NumbersPanel({ comparison, curve }: { comparison: Comparison[]; curve: CurveRow[] }) {
  const off = comparison.filter((row) => row.flag !== "ok").length
  return (
    <Card className="gap-0 py-0">
      <CardHeader className="px-4 pt-4 pb-3">
        <CardTitle className="text-sm font-medium">Next to a Wizards precon</CardTitle>
        <CardDescription className="flex items-center gap-2">
          <span className={cn("size-2 rounded-full", off ? "bg-warn" : "bg-pass")} />
          {off ? `${off} of ${comparison.length} numbers outside the usual range` : "Every number is in the usual range"}
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4 px-4 pb-4">
        {comparison.map((row) => (
          <div key={row.metric}>
            <div className="flex items-baseline justify-between gap-3">
              <span className="text-sm">{row.metric}</span>
              <span className="text-sm">
                <span className={cn("font-semibold", row.flag !== "ok" && "text-warn")}>{row.value}</span>
                <span className="ml-2 text-xs text-muted-foreground">{range(row.low, row.high)}</span>
              </span>
            </div>
            <RangeBar row={row} />
          </div>
        ))}
      </CardContent>
      <Separator />
      <CardHeader className="px-4 pt-4 pb-0">
        <CardTitle className="text-sm font-medium">Mana curve</CardTitle>
        <CardDescription>Nonland cards by mana value</CardDescription>
      </CardHeader>
      <CardContent className="px-2 pt-2 pb-3">
        <ChartContainer config={curveConfig} className="aspect-[16/10] w-full">
          <BarChart data={curve} barGap={2} margin={{ top: 8, right: 8, bottom: 0, left: 8 }}>
            <CartesianGrid vertical={false} />
            <XAxis dataKey="mv" tickLine={false} axisLine={false} tickMargin={8} />
            <ChartTooltip cursor={false} content={<ChartTooltipContent />} />
            <Bar dataKey="deck" fill="var(--color-deck)" radius={2} />
            <Bar dataKey="precon" fill="var(--color-precon)" radius={2} />
          </BarChart>
        </ChartContainer>
        <div className="mt-2 flex items-center gap-4 px-2 text-xs text-muted-foreground">
          <span className="flex items-center gap-1.5">
            <span className="size-2 rounded-sm bg-chart-1" /> This deck
          </span>
          <span className="flex items-center gap-1.5">
            <span className="size-2 rounded-sm bg-chart-4" /> Wizards precon
          </span>
        </div>
      </CardContent>
    </Card>
  )
}
