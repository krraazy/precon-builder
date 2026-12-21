import type { ReactNode } from "react"

import { ArrowRight } from "lucide-react"

import type { Idea } from "@/api/audit"
import { proxied } from "@/api/client"
import { cn } from "@/lib/utils"

/** One swap idea: the card, what the swap does to the audit's numbers, and where the idea comes from (how much the
 *  card is played, what the audit counts it as and how it knows). `children` is what the player can do with it. */
export function SwapIdea({ idea, children }: { idea: Idea; children?: ReactNode }) {
  const moved = idea.effects.filter((effect) => effect.change !== "same")
  const title = idea.cut && idea.add ? `Cut ${idea.cut}, add ${idea.add}` : idea.add ? `Add ${idea.add}` : `Cut ${idea.cut}`
  return (
    <li className="rounded-xl border bg-card p-4">
      <div className="flex gap-4">
        {idea.add_card?.image && <img src={proxied(idea.add_card.image)} alt="" loading="lazy" className="h-32 w-auto shrink-0 rounded-md border" />}
        <div className="min-w-0 flex-1">
          <p className="text-sm font-medium">{title}</p>
          {idea.add_card && (
            <p className="text-xs text-muted-foreground">
              {idea.add_card.type_line}
              {idea.price != null && ` · $${idea.price.toFixed(2)}`}
            </p>
          )}
          <ul className="mt-3 flex flex-col gap-1 text-sm">
            {moved.map((effect) => (
              <li key={effect.key} className="flex items-center gap-2">
                <span className="min-w-0 flex-1 truncate text-muted-foreground">{effect.label}</span>
                <span className="text-muted-foreground">{effect.before}</span>
                <ArrowRight className="size-3.5 text-muted-foreground" />
                <span className={cn("w-10 text-right font-semibold", effect.change === "better" ? "text-pass" : "text-fail")}>{effect.after}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
      <p className="mt-3 text-xs text-muted-foreground">
        {[idea.clean ? "Nothing else gets worse." : "Something else gets worse: see the red number.", idea.curve, idea.flavor, idea.combos_checked ? "" : "Combos weren't checked for this one."].filter(Boolean).join(" ")}
      </p>
      {(idea.why?.length ?? 0) > 0 && (
        <ul className="mt-2 space-y-0.5 border-t pt-2 text-xs text-muted-foreground">
          {idea.why?.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
      )}
      {children}
    </li>
  )
}
