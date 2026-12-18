import { cn } from "@/lib/utils"

type Status = "ok" | "low" | "high"

const clamp = (n: number) => Math.min(1, Math.max(0, n))

/** How close a number is to its target, 0 to 1, read from the same words the row shows ("7" against "10 to 12").
 *  On target is 1. A shortage is its share of the target. Too many never reads as fully fine. No target: null. */
export function meterScore(value: string, aim: string, status: Status): number | null {
  const targets = (aim.match(/[\d.]+/g) ?? []).map(Number)
  if (status === "ok") return /no target/i.test(aim) ? null : 1
  const have = parseFloat(value)
  if (Number.isNaN(have)) return 0
  if (status === "low") return Math.min(0.75, targets[0] > 0 ? clamp(have / targets[0]) : 0)
  const limit = targets.length ? targets[targets.length - 1] : 0
  return Math.min(0.75, 0.5 + 0.5 * (have > 0 ? clamp(limit / have) : 0))
}

/** Fail to warning to pass as the score rises, mixed from the three status colors so both themes stay muted. */
const shade = (score: number) =>
  score < 0.5
    ? `color-mix(in oklab, var(--warn) ${Math.round(score * 200)}%, var(--fail))`
    : `color-mix(in oklab, var(--pass) ${Math.round((score - 0.5) * 200)}%, var(--warn))`

/** A glass bar that fills with how close the number is: full and green on target, short and red far below it.
 *  Too many shows full, since nothing is missing, in the warning shade. */
export function MeterBar({ score, status, label, className }: { score: number | null; status: Status; label: string; className?: string }) {
  const color = score == null ? "transparent" : shade(score)
  const width = score == null ? 0 : status === "low" ? Math.max(score * 100, 4) : 100
  return (
    <div
      role="img"
      aria-label={label}
      title={label}
      className={cn("relative h-2.5 overflow-hidden rounded-sm border border-foreground/10 bg-foreground/5", className)}
    >
      <div
        className="absolute inset-y-0 left-0 rounded-[1px]"
        style={{
          width: `${width}%`,
          background: `linear-gradient(to bottom, color-mix(in oklab, ${color} 78%, white), ${color} 55%, color-mix(in oklab, ${color} 82%, black))`,
          opacity: 0.9,
        }}
      />
      {/* The sheen across the top half is what makes it read as glass. */}
      <div className="absolute inset-x-0 top-0 h-1/2 bg-gradient-to-b from-white/20 to-transparent" />
    </div>
  )
}
