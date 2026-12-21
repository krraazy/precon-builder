import { Bar, BarChart, CartesianGrid, XAxis } from "recharts"

import { ChartContainer, ChartTooltip, ChartTooltipContent, type ChartConfig } from "@/components/ui/chart"
import type { LandOdds } from "@/mocks/audit-detail"

const config = { pct: { label: "Chance (%)", color: "var(--chart-1)" } } satisfies ChartConfig

/** Draw odds from the land count, as the app counted them (pcb/odds.py). Facts only: no target and no verdict. */
export function LandOddsPanel({ odds }: { odds: LandOdds }) {
  const facts = [
    { label: "Lands in your opening seven", value: `${odds.average.toFixed(1)} on average` },
    { label: "Two, three or four lands in it", value: `${odds.keepable}%` },
    { label: "No land or one land", value: `${(odds.hand[0].pct + odds.hand[1].pct).toFixed(1)}%` },
    { label: "Five lands or more", value: `${odds.hand.slice(5).reduce((sum, row) => sum + row.pct, 0).toFixed(1)}%` },
  ]
  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
      <div>
        <p className="text-sm font-medium">Lands in your opening hand</p>
        <p className="text-sm text-muted-foreground">
          {odds.lands} lands in a library of {odds.library}. Plain counting, before any mulligan.
        </p>
        <ChartContainer config={config} className="mt-2 aspect-auto h-40 w-full">
          <BarChart data={odds.hand} margin={{ top: 4, right: 0, bottom: 0, left: 0 }}>
            <CartesianGrid vertical={false} />
            <XAxis dataKey="lands" tickLine={false} axisLine={false} tickMargin={6} />
            <ChartTooltip cursor={false} content={<ChartTooltipContent hideLabel />} />
            <Bar dataKey="pct" fill="var(--color-pct)" radius={2} maxBarSize={40} />
          </BarChart>
        </ChartContainer>
      </div>
      <div className="grid content-start gap-6 sm:grid-cols-2 lg:grid-cols-1 xl:grid-cols-2">
        <dl className="flex flex-col gap-2 text-sm">
          {facts.map((fact) => (
            <div key={fact.label} className="flex items-baseline justify-between gap-3">
              <dt className="text-muted-foreground">{fact.label}</dt>
              <dd className="font-semibold whitespace-nowrap">{fact.value}</dd>
            </div>
          ))}
        </dl>
        <div>
          <p className="text-sm font-medium">A land every turn</p>
          <dl className="mt-2 flex flex-col gap-2 text-sm">
            {odds.drops.map((drop) => (
              <div key={drop.turn} className="flex items-baseline justify-between gap-3">
                <dt className="text-muted-foreground">Through turn {drop.turn}</dt>
                <dd className="font-semibold">{drop.pct}%</dd>
              </div>
            ))}
          </dl>
        </div>
      </div>
    </div>
  )
}
