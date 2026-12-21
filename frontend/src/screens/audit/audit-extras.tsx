import type { ColumnDef } from "@tanstack/react-table"
import { Bar, BarChart, CartesianGrid, XAxis } from "recharts"

import { DataTable } from "@/components/data-table"
import { LandOddsPanel } from "@/components/land-odds"
import { MeterBar, meterScore } from "@/components/meter-bar"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { ChartContainer, ChartLegend, ChartLegendContent, ChartTooltip, ChartTooltipContent, type ChartConfig } from "@/components/ui/chart"
import { Separator } from "@/components/ui/separator"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { cn } from "@/lib/utils"
import type { Finding } from "@/mocks/audit"
import type { DetailMetric } from "@/mocks/audit-detail"

import { useAudit } from "./audit-context"
import { FindingRow } from "./category-section"

export function Section({ id, title, about, children }: { id: string; title: string; about: string; children: React.ReactNode }) {
  return (
    <Card id={id} className="scroll-mt-36 gap-0 py-0">
      <CardContent className="p-5">
        <h2 className="text-base font-semibold tracking-tight">{title}</h2>
        <p className="text-sm text-muted-foreground">{about}</p>
      </CardContent>
      {children}
    </Card>
  )
}

const metricColumns: ColumnDef<DetailMetric>[] = [
  {
    accessorKey: "label",
    header: "Check",
    meta: { grow: true },
    cell: ({ row }) => (
      <div>
        <span>{row.original.label}</span>
        {[row.original.note, row.original.why.length ? `Target from: ${row.original.why.join(", ").toLowerCase()}` : ""].filter(Boolean).map((line) => (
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

/** The three choices every target on the page follows from, and the turn plan they give. */
export function SetupCard() {
  const { dials } = useAudit().detail
  const facts = [
    { label: "Commander cost", value: `${dials.commanderCost} mana` },
    { label: "Commander's role", value: dials.role },
    { label: "How the deck wins", value: dials.style },
    { label: "Bracket", value: `${dials.bracket}, ${dials.bracketName}` },
    { label: "Target win turn", value: dials.winTurn },
    { label: "Archetype add-on", value: dials.module },
  ]
  return (
    <Card className="gap-0 py-0">
      <CardContent className="grid gap-6 p-5 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <div>
          <h2 className="text-base font-semibold tracking-tight">How this audit was set up</h2>
          <p className="text-sm text-muted-foreground">Every target below follows from these. Change them in Settings. Core Engine primer v{dials.primer}.</p>
          <dl className="mt-4 grid gap-x-6 gap-y-3 sm:grid-cols-2 xl:grid-cols-3">
            {facts.map((fact) => (
              <div key={fact.label}>
                <dt className="text-xs text-muted-foreground">{fact.label}</dt>
                <dd className="text-sm font-medium">{fact.value}</dd>
              </div>
            ))}
          </dl>
        </div>
        <div>
          <p className="text-sm font-medium">Your first turns</p>
          <ol className="mt-2 flex flex-col gap-2 text-sm">
            {dials.turns.map((step) => (
              <li key={step.turn} className="flex gap-3">
                <span className="w-14 shrink-0 text-muted-foreground">{step.turn}</span>
                <span>{step.do}</span>
              </li>
            ))}
          </ol>
        </div>
      </CardContent>
    </Card>
  )
}

/** Cards the audit read but isn't sure how to count: the player's answer decides. */
export function ConfirmCard() {
  const { detail, live, busy, answer } = useAudit()
  const { confirm } = detail
  if (!confirm.length) return null
  return (
    <Section id="audit-confirm" title="Cards to confirm" about="The audit isn't sure how these count. Your answer is saved for every later audit.">
      <ul className="flex flex-col gap-2 px-5 pb-5">
        {confirm.map((card) => (
          <li key={`${card.name}-${card.ask}`} className="flex flex-wrap items-center gap-x-4 gap-y-2 rounded-md bg-warn-surface px-3 py-2">
            <div className="min-w-0 flex-1 basis-72">
              <p className="text-sm font-medium">
                Is {card.name} {card.ask}?
              </p>
              <p className="text-sm text-muted-foreground">
                Counted for now: {card.why}.{card.decides && " Your answer could change the verdict."}
              </p>
            </div>
            <div className="flex gap-2">
              {[true, false].map((yes) => (
                <Button key={String(yes)} variant="outline" className="bg-card" disabled={!live || busy || !card.jobKey} onClick={() => void answer(card.name, card.jobKey ?? "", yes)}>
                  {yes ? "Yes" : "No"}
                </Button>
              ))}
            </div>
          </li>
        ))}
      </ul>
    </Section>
  )
}

const pileConfig = {
  have: { label: "This deck", color: "var(--chart-1)" },
  ideal: { label: "Usual shape", color: "var(--chart-3)" },
} satisfies ChartConfig

/** The whole curve next to the primer's usual shape, then every curve check. */
export function CurveCard({ findings }: { findings: Finding[] }) {
  const { curve } = useAudit().detail
  const crowded = curve.piles.filter((pile) => pile.crowded).map((pile) => `${pile.mv} mana`)
  return (
    <Section id="audit-curve" title="Curve" about="Nonland cards by mana value, next to the usual shape for a deck like this.">
      <CardContent className="px-5 pb-5">
        <ChartContainer config={pileConfig} className="aspect-auto h-48 w-full">
          <BarChart data={curve.piles} margin={{ top: 4, right: 0, bottom: 0, left: 0 }}>
            <CartesianGrid vertical={false} />
            <XAxis dataKey="mv" tickLine={false} axisLine={false} tickMargin={6} />
            <ChartTooltip cursor={false} content={<ChartTooltipContent />} />
            <ChartLegend content={<ChartLegendContent />} />
            <Bar dataKey="have" fill="var(--color-have)" radius={2} maxBarSize={36} />
            <Bar dataKey="ideal" fill="var(--color-ideal)" radius={2} maxBarSize={36} />
          </BarChart>
        </ChartContainer>
        {crowded.length > 0 && <p className="mt-2 text-sm text-warn">Crowded: {crowded.join(", ")}. A cost three or more cards over its usual count gets thinned first.</p>}
        {findings.length > 0 && (
          <ul className="mt-4 flex flex-col gap-2">
            {findings.map((finding) => (
              <li key={finding.key}>
                <FindingRow finding={finding} />
              </li>
            ))}
          </ul>
        )}
      </CardContent>
      <Separator />
      <DataTable columns={metricColumns} data={curve.notes} />
    </Section>
  )
}

/** Every nonland card, in the pile for its mana value. */
export function PilesCard() {
  const { curve } = useAudit().detail
  if (!curve.piles.some((pile) => pile.cards.length)) return null
  return (
    <Section id="audit-piles" title="Card by card" about="Every nonland card at its mana value. The usual count for a deck like this is beside each one.">
      <div className="grid gap-px border-t bg-border sm:grid-cols-2 xl:grid-cols-3">
        {curve.piles.map((pile) => (
          <div key={pile.mv} className="bg-card p-5">
            <p className="flex items-baseline gap-2 text-sm font-medium">
              {pile.mv} mana
              <span className={cn("font-semibold", pile.crowded && "text-warn")}>{pile.have}</span>
              <span className="text-xs font-normal text-muted-foreground">usually {pile.ideal}</span>
            </p>
            <ul className="mt-2 flex flex-col gap-1 text-sm text-muted-foreground">
              {pile.cards.map((name, i) => (
                <li key={`${name}-${i}`} className="truncate">
                  {name}
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </Section>
  )
}

/** What the land count means in draws. Counting only: it never changes the verdict. */
export function OddsCard() {
  const { odds } = useAudit().detail.curve
  if (!odds) return null
  return (
    <Section id="audit-odds" title="Land odds" about="What your land count means in real draws. These are plain odds, not targets, and they never change the verdict.">
      <CardContent className="px-5 pb-5">
        <LandOddsPanel odds={odds} />
      </CardContent>
    </Section>
  )
}

/** Deck legality and the bracket's limits, then the same numbers against every bracket. */
export function RulesCard({ findings }: { findings: Finding[] }) {
  const { rules, brackets, dials } = useAudit().detail
  return (
    <Section id="audit-rules" title="Rules and bracket" about="Legality and the bracket's limits can't be kept on purpose. The rest shows where this deck would sit in each bracket.">
      {findings.length > 0 && (
        <ul className="flex flex-col gap-2 px-5 pb-5">
          {findings.map((finding) => (
            <li key={finding.key}>
              <FindingRow finding={finding} />
            </li>
          ))}
        </ul>
      )}
      <Separator />
      <DataTable columns={metricColumns} data={rules} />
      <Separator />
      <Table>
        <TableHeader>
          <TableRow className="hover:bg-transparent">
            <TableHead className="px-3 text-xs text-muted-foreground">Against each bracket</TableHead>
            <TableHead className="px-3 text-right text-xs text-muted-foreground">You have</TableHead>
            {[1, 2, 3, 4].map((n) => (
              <TableHead key={n} className={cn("px-3 text-right text-xs", n === dials.bracket ? "text-foreground" : "text-muted-foreground")}>
                Bracket {n}
              </TableHead>
            ))}
          </TableRow>
        </TableHeader>
        <TableBody>
          {brackets.map((row) => (
            <TableRow key={row.key} className="hover:bg-elevated/60">
              <TableCell className="h-10 w-full px-3">{row.label}</TableCell>
              <TableCell className="px-3 text-right font-semibold">{row.have}</TableCell>
              {row.aims.map((aim, i) => (
                <TableCell key={i} className={cn("px-3 text-right whitespace-nowrap", row.off[i] ? "text-warn" : "text-muted-foreground", i + 1 === dials.bracket && !row.off[i] && "text-foreground")}>
                  {aim}
                </TableCell>
              ))}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </Section>
  )
}

/** The primer's stress tests. The audit never runs them and they never change the verdict: the player answers. */
export function TestsCard() {
  const { detail, live, busy, test: record } = useAudit()
  const { tests } = detail
  return (
    <Section id="audit-tests" title="Stress tests" about="Questions only you can answer at the table. They never change the verdict. Each one lists the numbers it leans on.">
      <ul className="flex flex-col">
        {tests.map((test) => (
          <li key={test.key} className="flex flex-wrap items-start gap-x-6 gap-y-3 border-t px-5 py-4">
            <div className="min-w-0 flex-1 basis-80">
              <p className="text-sm font-medium">{test.title}</p>
              <p className="text-sm text-muted-foreground">{test.question}</p>
              <p className="mt-2 flex flex-wrap gap-x-5 gap-y-1 text-xs text-muted-foreground">
                {test.numbers.map((n) => (
                  <span key={n.label}>
                    {n.label} <span className="font-semibold text-foreground">{n.value}</span> of {n.aim}
                  </span>
                ))}
              </p>
            </div>
            <div className="flex gap-2">
              {(["holds", "fails"] as const).map((result) => (
                <Button
                  key={result}
                  variant="outline"
                  aria-pressed={test.result === result}
                  disabled={!live || busy}
                  className={cn(test.result === result && (result === "holds" ? "border-transparent bg-pass-surface text-pass" : "border-transparent bg-fail-surface text-fail"))}
                  onClick={() => void record(test.key, test.result === result ? null : result)}
                >
                  {result === "holds" ? "Passes" : "Fails"}
                </Button>
              ))}
            </div>
          </li>
        ))}
      </ul>
    </Section>
  )
}
