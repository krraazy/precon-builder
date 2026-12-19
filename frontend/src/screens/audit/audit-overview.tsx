import { useMemo, useState } from "react"

import { Check, Share2, SlidersHorizontal, Swords, Undo2 } from "lucide-react"

import { auditApi } from "@/api/audit"
import { Alert, AlertAction, AlertDescription, AlertTitle } from "@/components/ui/alert"

import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { cn } from "@/lib/utils"
import { usePlaytest } from "@/screens/playtest/playtest-context"

import { ConfirmCard, CurveCard, RulesCard, SetupCard, TestsCard } from "./audit-extras"
import { CategorySection } from "./category-section"

import { useAudit } from "./audit-context"
import { FixesSheet } from "./fixes-sheet"
import { SettingsSheet } from "./settings-sheet"
import { StatusWord, tone } from "./status"

/** The open audit, or the sample one from src/mocks until a deck is audited. Every change goes to the app, which
 *  answers with the whole audit again. */
export function AuditOverview() {
  const { audit, detail, live, list, busy, error, clearError, ask, undo } = useAudit()
  const { test } = usePlaytest()
  const { verdict, counts, categories, other } = audit
  const ruleKeys = useMemo(() => new Set(detail.rules.map((rule) => rule.key)), [detail])
  const [settingsOpen, setSettingsOpen] = useState(false)
  const [copied, setCopied] = useState(false)
  const share = async () => {
    if (!audit.id) return
    try {
      const { text } = await auditApi.report(audit.id)
      await navigator.clipboard.writeText(text)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 2000)
    } catch {
      setCopied(false)
    }
  }
  return (
    <div className={cn("mx-auto flex w-full max-w-6xl flex-col gap-4", busy && "cursor-progress")}>
      {!live && (
        <Alert>
          <AlertTitle>This is a sample audit</AlertTitle>
          <AlertDescription>Audit your own deck to fix findings, keep them and answer questions.</AlertDescription>
          <AlertAction>
            <Button onClick={() => ask(true)}>Audit a deck</Button>
          </AlertAction>
        </Alert>
      )}
      {error && (
        <Alert className="border-transparent bg-fail-surface">
          <AlertTitle className="text-fail">That didn't work</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
          <AlertAction>
            <Button variant="ghost" onClick={clearError}>
              Dismiss
            </Button>
          </AlertAction>
        </Alert>
      )}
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
            {audit.canUndo && (
              <Button variant="outline" disabled={busy} onClick={() => void undo()}>
                <Undo2 />
                Undo
              </Button>
            )}
            <Button variant="outline" disabled={!live} onClick={() => setSettingsOpen(true)}>
              <SlidersHorizontal />
              Settings
            </Button>
            <Button variant="outline" disabled={!list} onClick={() => list && test(audit.deck, list)}>
              <Swords />
              Test Deck
            </Button>
            <Button variant="outline" disabled={!live} onClick={() => void share()}>
              {copied ? <Check /> : <Share2 />}
              {copied ? "Report copied" : "Share"}
            </Button>
          </div>
        </CardContent>
      </Card>

      <SetupCard />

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
                  category.findings.some((f) => !f.kept)
                    ? { status: category.findings.some((f) => f.blocks) ? "low" : "high", said: `${category.findings.filter((f) => !f.kept).length} to look at` }
                    : category.main
                }
              />
            </a>
          </Button>
        ))}
      </nav>

      <ConfirmCard />

      {categories.map((category) => (
        <CategorySection key={category.key} category={category} />
      ))}

      <CurveCard findings={other.filter((finding) => !ruleKeys.has(finding.key))} />
      <RulesCard findings={other.filter((finding) => ruleKeys.has(finding.key))} />
      <TestsCard />
      <FixesSheet />
      <SettingsSheet open={settingsOpen} onOpenChange={setSettingsOpen} />
    </div>
  )
}
