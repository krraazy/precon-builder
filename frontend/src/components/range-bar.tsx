import { cn } from "@/lib/utils"

/** Where a number sits against its target: a band for the target, a tick for the number. `high: null` = "or more". */
export function RangeBar({
  value,
  low,
  high,
  tone = "ok",
  className,
}: {
  value: number
  low: number
  high: number | null
  tone?: "ok" | "warn" | "fail"
  className?: string
}) {
  const top = high ?? Math.max(low, value) * 1.25
  const span = Math.max(top - low, top * 0.05, 0.1)
  const min = Math.max(0, Math.min(low, value) - span)
  const max = Math.max(top, value) + (high == null ? 0 : span)
  const at = (n: number) => `${Math.min(100, Math.max(0, ((n - min) / (max - min)) * 100))}%`
  return (
    <div className={cn("relative h-1.5 rounded-sm bg-elevated", className)}>
      <div className="absolute inset-y-0 rounded-sm bg-muted-foreground/40" style={{ left: at(low), right: `calc(100% - ${at(top)})` }} />
      <div
        className={cn("absolute -inset-y-1 w-0.5 rounded-sm", tone === "ok" ? "bg-foreground" : tone === "warn" ? "bg-warn" : "bg-fail")}
        style={{ left: at(value) }}
      />
    </div>
  )
}
