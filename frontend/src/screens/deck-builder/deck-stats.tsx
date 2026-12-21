import { Bar, BarChart, CartesianGrid, XAxis, YAxis } from "recharts"

import type { CurveKind } from "@/api/deck"
import { LandOddsPanel } from "@/components/land-odds"
import { Alert, AlertAction, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { ChartContainer, ChartLegend, ChartLegendContent, ChartTooltip, ChartTooltipContent, type ChartConfig } from "@/components/ui/chart"

import { useDeck } from "./deck-context"
import { price } from "./format"

// Five grays for the five kinds a curve bar is split into; instants and sorceries share one.
const kindConfig = {
  Creature: { label: "Creatures", color: "var(--chart-1)" },
  Spells: { label: "Instants and sorceries", color: "var(--chart-2)" },
  Artifact: { label: "Artifacts", color: "var(--chart-3)" },
  Enchantment: { label: "Enchantments", color: "var(--chart-4)" },
  Other: { label: "Everything else", color: "var(--chart-5)" },
} satisfies ChartConfig
const colorConfig = {
  pips: { label: "Symbols in costs", color: "var(--chart-1)" },
  sources: { label: "Cards that make it", color: "var(--chart-3)" },
} satisfies ChartConfig
const COLOR_NAMES: Record<string, string> = { W: "White", U: "Blue", B: "Black", R: "Red", G: "Green" }

function Panel({ title, about, children }: { title: string; about: string; children: React.ReactNode }) {
  return (
    <Card className="gap-0 py-0">
      <CardContent className="p-5">
        <h2 className="text-base font-semibold tracking-tight">{title}</h2>
        <p className="text-sm text-muted-foreground">{about}</p>
        <div className="mt-4">{children}</div>
      </CardContent>
    </Card>
  )
}

/** The open deck's own numbers, as the app counted them. Facts only: no targets and no judgment here. How the deck
 *  measures up is the audit's job. */
export function DeckStats() {
  const { deck, live, ask } = useDeck()
  const { stats } = deck
  const curve = stats.curve_kinds.map((row, i, all) => ({
    mv: i === all.length - 1 ? `${row.mv}+` : String(row.mv),
    Creature: row.Creature,
    Spells: row.Instant + row.Sorcery,
    Artifact: row.Artifact,
    Enchantment: row.Enchantment,
    Other: row.Other,
  }))
  const colors = stats.colors.map((row) => ({ color: COLOR_NAMES[row.color] ?? row.color, pips: row.pips, sources: row.sources }))
  const allPips = stats.colors.reduce((sum, row) => sum + row.pips, 0)
  const facts = [
    { label: "Cards", value: String(stats.cards), note: "of 100" },
    { label: "Lands", value: String(stats.lands), note: `${stats.nonlands} other cards` },
    { label: "Average mana value", value: stats.avg_mv == null ? "–" : stats.avg_mv.toFixed(2), note: "lands left out" },
    { label: "Middle mana value", value: stats.median_mv == null ? "–" : String(stats.median_mv), note: "half cost this or less" },
    { label: "Price", value: price(stats.price), note: stats.priced ? "in all" : "some unpriced" },
  ]
  const kinds = Object.keys(kindConfig) as (CurveKind | "Spells")[]

  return (
    <div className="mx-auto flex w-full max-w-6xl flex-col gap-4">
      {!live && (
        <Alert>
          <AlertTitle>This is a sample deck</AlertTitle>
          <AlertDescription>Start your own to see its numbers here.</AlertDescription>
          <AlertAction>
            <Button onClick={() => ask("new")}>Start a deck</Button>
          </AlertAction>
        </Alert>
      )}
      <dl className="grid grid-cols-2 gap-4 md:grid-cols-5">
        {facts.map((fact) => (
          <div key={fact.label} className="rounded-xl border bg-card p-4">
            <dt className="text-xs text-muted-foreground">{fact.label}</dt>
            <dd className="mt-1 text-2xl font-semibold tracking-tight">{fact.value}</dd>
            <dd className="text-xs text-muted-foreground">{fact.note}</dd>
          </div>
        ))}
      </dl>

      <Panel title="Mana curve" about="Nonland cards at each mana value, split by card type. The commander is counted.">
        <ChartContainer config={kindConfig} className="aspect-auto h-64 w-full">
          <BarChart data={curve} margin={{ top: 4, right: 0, bottom: 0, left: 0 }}>
            <CartesianGrid vertical={false} />
            <XAxis dataKey="mv" tickLine={false} axisLine={false} tickMargin={6} />
            <YAxis allowDecimals={false} tickLine={false} axisLine={false} width={28} />
            <ChartTooltip cursor={false} content={<ChartTooltipContent />} />
            <ChartLegend content={<ChartLegendContent />} />
            {kinds.map((kind, i) => (
              <Bar key={kind} dataKey={kind} stackId="curve" fill={`var(--color-${kind})`} radius={i === kinds.length - 1 ? [2, 2, 0, 0] : 0} maxBarSize={56} />
            ))}
          </BarChart>
        </ChartContainer>
      </Panel>

      <div className="grid gap-4 lg:grid-cols-2">
        <Panel title="Card types" about="How many of each, the commander included.">
          <ul className="flex flex-col gap-3">
            {stats.types.map((row) => (
              <li key={row.type}>
                <div className="flex items-baseline justify-between gap-3 text-sm">
                  <span>{row.type}</span>
                  <span className="font-semibold">{row.count}</span>
                </div>
                <div className="mt-1.5 h-1 rounded-sm bg-elevated">
                  <div className="h-full rounded-sm bg-foreground/70" style={{ width: `${Math.round((row.count / Math.max(1, stats.cards)) * 100)}%` }} />
                </div>
              </li>
            ))}
            {stats.types.length === 0 && <li className="text-sm text-muted-foreground">No cards yet.</li>}
          </ul>
        </Panel>
        <Panel title="Colors" about="Mana symbols in your costs, next to the cards that make each color.">
          {colors.length ? (
            <>
              <ChartContainer config={colorConfig} className="aspect-auto h-48 w-full">
                <BarChart data={colors} margin={{ top: 4, right: 0, bottom: 0, left: 0 }}>
                  <CartesianGrid vertical={false} />
                  <XAxis dataKey="color" tickLine={false} axisLine={false} tickMargin={6} />
                  <ChartTooltip cursor={false} content={<ChartTooltipContent />} />
                  <ChartLegend content={<ChartLegendContent />} />
                  <Bar dataKey="pips" fill="var(--color-pips)" radius={2} maxBarSize={36} />
                  <Bar dataKey="sources" fill="var(--color-sources)" radius={2} maxBarSize={36} />
                </BarChart>
              </ChartContainer>
              <dl className="mt-3 flex flex-col gap-1 text-sm">
                {stats.colors.map((row) => (
                  <div key={row.color} className="flex items-baseline justify-between gap-3">
                    <dt className="text-muted-foreground">{COLOR_NAMES[row.color] ?? row.color}</dt>
                    <dd>
                      <span className="font-semibold">{allPips ? Math.round((row.pips / allPips) * 100) : 0}%</span>
                      <span className="text-muted-foreground"> of your symbols, {row.sources} {row.sources === 1 ? "source" : "sources"}</span>
                    </dd>
                  </div>
                ))}
              </dl>
            </>
          ) : (
            <p className="text-sm text-muted-foreground">No colored cards yet.</p>
          )}
        </Panel>
      </div>

      <Panel title="Land odds" about="What your land count means in real draws. Plain odds, not advice.">
        {stats.odds ? <LandOddsPanel odds={stats.odds} /> : <p className="text-sm text-muted-foreground">Add more cards and the odds show here.</p>}
      </Panel>
    </div>
  )
}
