import { useEffect, useState } from "react"

import { auditApi, type Idea } from "@/api/audit"
import { SwapIdea } from "@/components/swap-idea"
import { Button } from "@/components/ui/button"
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from "@/components/ui/sheet"
import { Skeleton } from "@/components/ui/skeleton"

import { useAudit } from "./audit-context"

function IdeaCard({ idea }: { idea: Idea }) {
  const { swap, fix, busy } = useAudit()
  return (
    <SwapIdea idea={idea}>
      <Button className="mt-3 w-full" disabled={busy} onClick={() => void swap(idea.cut, idea.add).then((ok) => ok && fix(null))}>
        Make this swap
      </Button>
    </SwapIdea>
  )
}

/** Swap ideas for one finding. The app proves each one by auditing the deck it would make. */
export function FixesSheet() {
  const { audit, fixing, fix } = useAudit()
  const [found, setFound] = useState<{ key: string; ideas: Idea[]; error: string } | null>(null)
  const finding = [...audit.categories.flatMap((c) => c.findings), ...audit.other].find((f) => f.key === fixing)

  useEffect(() => {
    if (!fixing || !audit.id) return
    let on = true
    auditApi
      .ideas(audit.id, fixing)
      .then((got) => on && setFound({ key: fixing, ideas: got.ideas, error: "" }))
      .catch((e: Error) => on && setFound({ key: fixing, ideas: [], error: e.message }))
    return () => {
      on = false
    }
  }, [fixing, audit.id])

  const ready = found && found.key === fixing ? found : null
  return (
    <Sheet open={!!fixing} onOpenChange={(open) => !open && fix(null)}>
      <SheetContent className="w-full gap-0 sm:max-w-xl">
        <SheetHeader className="border-b">
          <SheetTitle>Ways to fix this</SheetTitle>
          <SheetDescription>{finding?.text ?? "Swap ideas for this number."}</SheetDescription>
        </SheetHeader>
        <div className="flex-1 overflow-y-auto p-4">
          {!ready ? (
            <div className="flex flex-col gap-3" aria-label="Looking for swaps">
              {[0, 1, 2].map((n) => (
                <Skeleton key={n} className="h-48 rounded-xl" />
              ))}
              <p className="text-sm text-muted-foreground">Looking for swaps. The first look at a commander takes up to a minute.</p>
            </div>
          ) : ready.error ? (
            <p className="rounded-md bg-fail-surface px-3 py-2 text-sm text-fail">{ready.error}</p>
          ) : ready.ideas.length === 0 ? (
            <p className="text-sm text-muted-foreground">No swap helps this number without making another one worse. You can keep it as it is.</p>
          ) : (
            <ul className="flex flex-col gap-3">
              {ready.ideas.map((idea) => (
                <IdeaCard key={`${idea.cut}-${idea.add}`} idea={idea} />
              ))}
            </ul>
          )}
        </div>
      </SheetContent>
    </Sheet>
  )
}
