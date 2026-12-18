import { Bar, BarChart, CartesianGrid, XAxis } from "recharts"

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { ChartContainer, ChartTooltip, ChartTooltipContent, type ChartConfig } from "@/components/ui/chart"
import { Separator } from "@/components/ui/separator"

import { price } from "./format"
import type { DeckView } from "./view"

const curveConfig = { count: { label: "Cards", color: "var(--chart-1)" } } satisfies ChartConfig
const COLOR_NAMES: Record<string, string> = { W: "White", U: "Blue", B: "Black", R: "Red", G: "Green" }

function Share({ label, value, share }: { label: string; value: string; share: number }) {
  return (
    <div>
      <div className="flex items-baseline justify-between gap-3">
        <span className="text-sm">{label}</span>
        <span className="text-sm font-semibold">{value}</span>
      </div>
      <div className="mt-1.5 h-1 rounded-sm bg-elevated">
        <div className="h-full rounded-sm bg-foreground/70" style={{ width: `${Math.round(Math.min(1, share) * 100)}%` }} />
      </div>
    </div>
  )
}

/** The deck's own numbers, as the app counted them. No targets here: how the deck measures up is the audit's job. */
export function NumbersPanel({ stats }: { stats: DeckView["stats"] }) {
  const curve = stats.curve.map((row, i, all) => ({ mv: i === all.length - 1 ? `${row.mv}+` : String(row.mv), count: row.count }))
  const most = Math.max(1, ...stats.colors.map((c) => Math.max(c.pips, c.sources)))
  return (
    <Card className="gap-0 py-0">
      <CardHeader className="px-4 pt-4 pb-3">
        <CardTitle className="text-sm font-medium">This deck</CardTitle>
      </CardHeader>
      <CardContent className="grid grid-cols-3 gap-2 px-4 pb-4">
        {[
          ["Cards", `${stats.cards}`, "of 100"],
          ["Average", stats.avg_mv == null ? "–" : stats.avg_mv.toFixed(2), "mana value"],
          ["Price", price(stats.price), stats.priced ? "in all" : "some unpriced"],
        ].map(([label, value, note]) => (
          <div key={label} className="rounded-md border bg-background p-3">
            <p className="text-xs text-muted-foreground">{label}</p>
            <p className="mt-1 text-base font-semibold tracking-tight">{value}</p>
            <p className="text-xs text-muted-foreground">{note}</p>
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
          <BarChart data={curve} margin={{ top: 8, right: 8, bottom: 0, left: 8 }}>
            <CartesianGrid vertical={false} />
            <XAxis dataKey="mv" tickLine={false} axisLine={false} tickMargin={8} />
            <ChartTooltip cursor={false} content={<ChartTooltipContent />} />
            <Bar dataKey="count" fill="var(--color-count)" radius={2} />
          </BarChart>
        </ChartContainer>
      </CardContent>
      {stats.types.length > 0 && (
        <>
          <Separator />
          <CardHeader className="px-4 pt-4 pb-3">
            <CardTitle className="text-sm font-medium">Card types</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-3 px-4 pb-4">
            {stats.types.map((row) => (
              <Share key={row.type} label={row.type} value={String(row.count)} share={row.count / Math.max(1, stats.cards)} />
            ))}
          </CardContent>
        </>
      )}
      {stats.colors.length > 0 && (
        <>
          <Separator />
          <CardHeader className="px-4 pt-4 pb-3">
            <CardTitle className="text-sm font-medium">Colors</CardTitle>
            <CardDescription>Mana symbols in costs, and cards that make that color</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-4 px-4 pb-4">
            {stats.colors.map((row) => (
              <div key={row.color} className="flex flex-col gap-2">
                <p className="text-sm font-medium">{COLOR_NAMES[row.color] ?? row.color}</p>
                <Share label="Symbols" value={String(row.pips)} share={row.pips / most} />
                <Share label="Sources" value={String(row.sources)} share={row.sources / most} />
              </div>
            ))}
          </CardContent>
        </>
      )}
    </Card>
  )
}
