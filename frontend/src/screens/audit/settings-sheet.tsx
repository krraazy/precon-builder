import { useState } from "react"

import type { AuditSettings } from "@/api/audit"
import { Button } from "@/components/ui/button"
import { Sheet, SheetContent, SheetDescription, SheetFooter, SheetHeader, SheetTitle } from "@/components/ui/sheet"

import { useAudit } from "./audit-context"
import { SetupFields } from "./audit-dialog"

function SettingsForm({ settings, onDone }: { settings: AuditSettings; onDone: () => void }) {
  const { saveSettings, busy } = useAudit()
  const [draft, setDraft] = useState(settings)
  return (
    <>
      <div className="flex-1 overflow-y-auto p-4 [&>div]:sm:grid-cols-1">
        <SetupFields bracket={draft.bracket} role={draft.role ?? ""} profile={draft.profile} onChange={(next) => setDraft((old) => ({ ...old, ...next }))} />
      </div>
      <SheetFooter className="border-t">
        <Button disabled={busy} onClick={() => void saveSettings(draft).then((ok) => ok && onDone())}>
          {busy ? "Checking again..." : "Save and check again"}
        </Button>
      </SheetFooter>
    </>
  )
}

/** The setup choices of the open audit. Saving them audits the same list again. */
export function SettingsSheet({ open, onOpenChange }: { open: boolean; onOpenChange: (open: boolean) => void }) {
  const { settings } = useAudit()
  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className="w-full gap-0 sm:max-w-md">
        <SheetHeader className="border-b">
          <SheetTitle>Audit settings</SheetTitle>
          <SheetDescription>Every target on the page follows from these three answers.</SheetDescription>
        </SheetHeader>
        {settings && open && <SettingsForm settings={settings} onDone={() => onOpenChange(false)} />}
      </SheetContent>
    </Sheet>
  )
}
