import { cn } from "@/lib/utils"
import type { Metric, Status } from "@/mocks/audit"

/** Too few blocks sign-off (fail tint), too many is a watch item (warning tint), on target stays quiet. */
export const tone = (status: Status) => (status === "low" ? "fail" : status === "high" ? "warn" : "ok")

export function StatusWord({ metric, className }: { metric: Pick<Metric, "status" | "said">; className?: string }) {
  const t = tone(metric.status)
  return (
    <span className={cn("inline-flex items-center gap-1.5 text-xs whitespace-nowrap", t === "fail" ? "text-fail" : t === "warn" ? "text-warn" : "text-muted-foreground", className)}>
      <span className={cn("size-1.5 rounded-full", t === "fail" ? "bg-fail" : t === "warn" ? "bg-warn" : "bg-muted-foreground/60")} />
      {metric.said}
    </span>
  )
}
