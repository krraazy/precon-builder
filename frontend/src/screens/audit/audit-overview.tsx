import { Share2, SlidersHorizontal } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { cn } from "@/lib/utils"
import { audit } from "@/mocks/audit"

import { CategorySection } from "./category-section"
import { StatusWord, tone } from "./status"

/** Phase 3, static: a real audit from src/mocks, no API calls. Nothing here changes the deck yet. */
export function AuditOverview() {
  const { verdict, counts, categories, other } = audit
  return (
    <div className="mx-auto flex w-full max-w-6xl flex-col gap-4">
      <Card className="gap-0 py-0">
        <CardContent className="flex flex-wrap items-center gap-x-8 gap-y-4 p-5">
          <div className="min-w-0 flex-1 basis-80">
            <p className="flex items-center gap-2 text-xs font-medium text-muted-foreground">
              <span className={cn("size-2 rounded-full", verdict.signedOff ? "bg-pass" : "bg-fail")} />
              {audit.deck} · Bracket {audit.bracket}
            </p>
            <h2 className="mt-1 text-2xl leading-8 font-semibold tracking-tight">{verdict.headline}</h2>
          </div>
          <dl className="flex gap-8">
            {[
              { label: "Need a fix", value: counts.fix, cls: "text-fail" },
              { label: "Worth a look", value: counts.watch, cls: "text-warn" },
              { label: "Cards to confirm", value: counts.confirm, cls: "" },
            ].map((item) => (
              <div key={item.label}>
                <dt className="text-xs text-muted-foreground">{item.label}</dt>
                <dd className={cn("text-2xl font-semibold tracking-tight", item.cls)}>{item.value}</dd>
              </div>
            ))}
          </dl>
          <div className="flex gap-2">
            <Button variant="outline">
              <SlidersHorizontal />
              Settings
            </Button>
            <Button variant="outline">
              <Share2 />
              Share
            </Button>
          </div>
        </CardContent>
      </Card>

      <nav aria-label="Categories" className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-6">
        {categories.map((category) => (
          <Button
            key={category.key}
            asChild
            variant="outline"
            className="h-auto flex-col items-start gap-1 rounded-xl bg-card p-4 text-left font-normal hover:bg-elevated"
          >
            <a href={`#audit-${category.key}`}>
              <span className="text-xs text-muted-foreground">{category.title}</span>
              <span className="flex w-full items-baseline gap-2">
                <span className={cn("text-2xl font-semibold tracking-tight", tone(category.main.status) === "fail" && "text-fail")}>
                  {category.main.value}
                </span>
                <span className="truncate text-xs text-muted-foreground">of {category.main.aim}</span>
              </span>
              <StatusWord
                metric={
                  category.findings.length
                    ? { status: category.findings.some((f) => f.blocks) ? "low" : "high", said: `${category.findings.length} to look at` }
                    : category.main
                }
              />
            </a>
          </Button>
        ))}
      </nav>

      {categories.map((category) => (
        <CategorySection key={category.key} category={category} />
      ))}

      {other.length > 0 && (
        <Card className="gap-0 py-0">
          <CardContent className="p-5">
            <h2 className="text-base font-semibold tracking-tight">Curve and rules</h2>
            <p className="text-sm text-muted-foreground">Findings that belong to the whole deck, not one category.</p>
            <ul className="mt-4 flex flex-col gap-2">
              {other.map((finding) => (
                <li key={finding.key} className={cn("rounded-md px-3 py-2", finding.blocks ? "bg-fail-surface" : "bg-warn-surface")}>
                  <p className={cn("text-sm font-medium", finding.blocks ? "text-fail" : "text-warn")}>{finding.text}</p>
                  <p className="text-sm text-muted-foreground">{finding.risk}</p>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
