import { useMemo, useState } from "react"

import { Check, Layers, Share2, SlidersHorizontal, Swords, Undo2 } from "lucide-react"

import { auditApi } from "@/api/audit"
import { Alert, AlertAction, AlertDescription, AlertTitle } from "@/components/ui/alert"

import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { cn } from "@/lib/utils"
import { useGoTab } from "@/components/tab-context"
import { useDeck } from "@/screens/deck-builder/deck-context"
import { usePlaytest } from "@/screens/playtest/use-playtest"

import { AuditCards } from "./audit-cards"
import { ConfirmCard, CurveCard, OddsCard, PilesCard, RulesCard, SetupCard, TestsCard } from "./audit-extras"
import { CategorySection } from "./category-section"

import { useAudit } from "./audit-context"
import { FixesSheet } from "./fixes-sheet"
import { SettingsSheet } from "./settings-sheet"
import { StatusWord, tone } from "./status"

/** The open audit, or the sample one from src/mocks until a deck is audited. Every change goes to the app, which
 *  answers with the whole audit again. The verdict stays on top of all four tabs: Overview (the categories), Curve,
 *  Cards (every card with what it counts as) and Checks (rules, bracket, cards to confirm, stress tests). */
export function AuditScreen({ tab }: { tab: string }) {
  const { audit, detail, live, list, busy, error, clearError, ask, undo } = useAudit()
  const { test } = usePlaytest()
  const { create } = useDeck()
  const goTab = useGoTab()
  const { verdict, counts, categories, other } = audit
  const ruleKeys = useMemo(() => new Set(detail.rules.map((rule) => rule.key)), [detail])
  const [settingsOpen, setSettingsOpen] = useState(false)
  const [copied, setCopied] = useState(false)
  const curveFindings = other.filter((finding) => !ruleKeys.has(finding.key))
  const ruleFindings = other.filter((finding) => ruleKeys.has(finding.key))
  // A new deck in My Decks from the list as it stands now, swaps included. No other deck is changed.
  const saveDeck = async () => {
    if (await create({ name: audit.deck, text: audit.decklist })) window.location.hash = "deck"
  }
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
          <div className="flex flex-wrap gap-2">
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
            <Button variant="outline" disabled={!live || busy || !audit.decklist} onClick={() => void saveDeck()}>
              <Layers />
              Save as a deck
            </Button>
            <Button variant="outline" disabled={!live} onClick={() => void share()}>
              {copied ? <Check /> : <Share2 />}
              {copied ? "Report copied" : "Share"}
            </Button>
          </div>
        </CardContent>
      </Card>

      {tab === "Overview" && (
        <>
          <SetupCard />
          <nav aria-label="Categories" className="grid grid-cols-2 gap-4 md:grid-cols-4">
            {categories.map((category) => (
              <Button key={category.key} asChild variant="outline" className="h-auto flex-col items-start gap-1 rounded-xl bg-card p-4 text-left font-normal hover:bg-elevated">
                <a href={`#audit-${category.key}`} onClick={(e) => { e.preventDefault(); document.getElementById(`audit-${category.key}`)?.scrollIntoView({ behavior: "smooth" }) }}>
                  <span className="text-xs text-muted-foreground">{category.title}</span>
                  <span className="flex w-full items-baseline gap-2">
                    <span className={cn("text-2xl font-semibold tracking-tight", tone(category.main.status) === "fail" && "text-fail")}>{category.main.value}</span>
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
            {[
              { tab: "Curve", title: "Curve", about: "The shape of your mana values", findings: curveFindings },
              { tab: "Checks", title: "Rules and bracket", about: "Legality and the bracket's limits", findings: ruleFindings },
            ].map((link) => {
              const open = link.findings.filter((f) => !f.kept)
              return (
                <Button key={link.tab} variant="outline" className="h-auto flex-col items-start gap-1 rounded-xl bg-card p-4 text-left font-normal hover:bg-elevated" onClick={() => goTab(link.tab)}>
                  <span className="text-xs text-muted-foreground">{link.title}</span>
                  <span className="w-full truncate text-sm">{link.about}</span>
                  <StatusWord metric={open.length ? { status: open.some((f) => f.blocks) ? "low" : "high", said: `${open.length} to look at` } : { status: "ok", said: "nothing to look at" }} />
                </Button>
              )
            })}
          </nav>
          <ConfirmCard />
          {categories.map((category) => (
            <CategorySection key={category.key} category={category} />
          ))}
        </>
      )}
      {tab === "Curve" && (
        <>
          <CurveCard findings={curveFindings} />
          <PilesCard />
          <OddsCard />
        </>
      )}
      {tab === "Cards" && <AuditCards />}
      {tab === "Checks" && (
        <>
          <RulesCard findings={ruleFindings} />
          <ConfirmCard />
          <TestsCard />
        </>
      )}
      <FixesSheet />
      <SettingsSheet open={settingsOpen} onOpenChange={setSettingsOpen} />
    </div>
  )
}
