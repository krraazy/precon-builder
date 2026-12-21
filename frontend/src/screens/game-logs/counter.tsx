import { useState } from "react"

import { ArrowLeftRight, Check, Pin } from "lucide-react"

import type { AuditLine } from "@/api/games"
import { Button } from "@/components/ui/button"

import { SwapsSheet } from "./swaps-sheet"

const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`

/** How often something came up, as a bar of the games it was watched in, and under it the lines of the player's own
 *  audit of this deck that speak to it: log evidence beside the constitution's number, with no grade on either. The
 *  pin sends the pair to the builder's side panel as a note, only when the player asks. Request swaps (only with an
 *  audit, only on the player's click) opens swap ideas for those lines. */
export function Counter({ label, n, of, check, pin, swaps }: { label: string; n: number; of: number; check: AuditLine[]; pin: { state: "off" | "ready" | "done"; why: string; go: () => void }; swaps?: { deck: string; counter: string } | null }) {
  const [asking, setAsking] = useState(false)
  return (
    <div className="rounded-lg border p-3">
      <div className="flex items-baseline justify-between gap-3 text-sm">
        <span>{label}</span>
        <span className="shrink-0 text-muted-foreground tabular-nums">
          {n} of {plural(of, "game")}
        </span>
      </div>
      <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-elevated" aria-hidden>
        <div className="h-full rounded-full bg-foreground/60" style={{ width: `${of ? (100 * n) / of : 0}%` }} />
      </div>
      {check.length > 0 && (
        <dl className="mt-3 space-y-1 text-sm">
          {check.map((row) => (
            <div key={row.key} className="flex items-baseline justify-between gap-3">
              <dt className="text-muted-foreground">{row.label}</dt>
              <dd className="text-right tabular-nums">
                {row.value} <span className="text-muted-foreground">· the audit aims for {row.aim}</span>
              </dd>
            </div>
          ))}
        </dl>
      )}
      <div className="mt-2 flex items-center justify-between gap-3">
        <span className="text-xs text-muted-foreground">{pin.why}</span>
        <div className="flex shrink-0 flex-wrap justify-end gap-2">
          {swaps && (
            <Button variant="outline" className="h-10" onClick={() => setAsking(true)}>
              <ArrowLeftRight />
              Request swaps
            </Button>
          )}
          <Button variant="outline" className="h-10" disabled={pin.state !== "ready"} onClick={pin.go}>
            {pin.state === "done" ? <Check /> : <Pin />}
            {pin.state === "done" ? "Pinned" : "Pin to builder"}
          </Button>
        </div>
      </div>
      {asking && swaps && <SwapsSheet deck={swaps.deck} counter={swaps.counter} label={label} onClose={() => setAsking(false)} />}
    </div>
  )
}

