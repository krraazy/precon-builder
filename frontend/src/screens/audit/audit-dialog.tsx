import { useEffect, useState } from "react"

import { auditApi, type SavedAudit } from "@/api/audit"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Textarea } from "@/components/ui/textarea"

import { useAudit } from "./audit-context"
import { BRACKETS, PLANS, ROLES } from "./view"

const capital = (text: string) => text.charAt(0).toUpperCase() + text.slice(1)

/** The three setup choices every target follows from. Used when starting an audit and in its settings. */
export function SetupFields({ bracket, role, profile, onChange }: { bracket: number; role: string; profile: string; onChange: (next: { bracket?: number; role?: string; profile?: string }) => void }) {
  return (
    <div className="grid gap-4 sm:grid-cols-3">
      <div className="flex flex-col gap-2">
        <Label htmlFor="audit-bracket">How strong is your table?</Label>
        <Select value={String(bracket)} onValueChange={(v) => onChange({ bracket: Number(v) })}>
          <SelectTrigger id="audit-bracket" className="h-10 w-full">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {BRACKETS.map(([n, name]) => (
              <SelectItem key={n} value={String(n)}>
                Bracket {n}, {name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
      <div className="flex flex-col gap-2">
        <Label htmlFor="audit-role">What does your commander do?</Label>
        <Select value={role} onValueChange={(v) => onChange({ role: v })}>
          <SelectTrigger id="audit-role" className="h-10 w-full">
            <SelectValue placeholder="Pick one" />
          </SelectTrigger>
          <SelectContent>
            {ROLES.map(([key, label]) => (
              <SelectItem key={key} value={key}>
                {label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
      <div className="flex flex-col gap-2">
        <Label htmlFor="audit-profile">How does the deck win?</Label>
        <Select value={profile} onValueChange={(v) => onChange({ profile: v })}>
          <SelectTrigger id="audit-profile" className="h-10 w-full">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {PLANS.map(([key, label]) => (
              <SelectItem key={key} value={key}>
                {capital(label)}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
    </div>
  )
}

/** Paste a decklist and audit it, or reopen a saved audit. */
export function AuditDialog() {
  const { asking, ask, draft, start, open, busy, error, clearError } = useAudit()
  const [text, setText] = useState("")
  // "Audit this deck" opens the dialog with that deck's list already in it.
  const [seen, setSeen] = useState("")
  if (draft !== seen) {
    setSeen(draft)
    if (draft) setText(draft)
  }
  const [commander, setCommander] = useState("")
  const [setup, setSetup] = useState({ bracket: 3, role: "", profile: "P1" })
  const [saved, setSaved] = useState<SavedAudit[]>([])

  useEffect(() => {
    if (!asking) return
    let on = true
    auditApi
      .list()
      .then((got) => on && setSaved(got.audits))
      .catch(() => on && setSaved([]))
    return () => {
      on = false
    }
  }, [asking])

  const close = (next: boolean) => {
    if (!next) clearError()
    ask(next)
  }
  const done = (ok: boolean) => {
    if (!ok) return
    setText("")
    setCommander("")
    ask(false)
    window.location.hash = "audit"
  }

  return (
    <Dialog open={asking} onOpenChange={close}>
      <DialogContent className="sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>Audit a deck</DialogTitle>
          <DialogDescription>Paste the decklist, one card per line, with your commander under a line that says Commander. The audit takes about a minute.</DialogDescription>
        </DialogHeader>
        <form
          className="flex flex-col gap-4"
          onSubmit={(event) => {
            event.preventDefault()
            void start({ text, commander, ...setup }).then(done)
          }}
        >
          <div className="flex flex-col gap-2">
            <Label htmlFor="audit-text">Decklist</Label>
            <Textarea id="audit-text" value={text} onChange={(e) => setText(e.target.value)} placeholder={"Commander\n1 Anowon, the Ruin Thief\n\nDeck\n1 Sol Ring\n1 Counterspell\n..."} className="h-48 resize-none font-mono text-sm tabular-nums" required />
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="audit-commander">Commander, if the list doesn't name it</Label>
            <Input id="audit-commander" value={commander} onChange={(e) => setCommander(e.target.value)} className="h-10" />
          </div>
          <SetupFields {...setup} onChange={(next) => setSetup((old) => ({ ...old, ...next }))} />
          {error && (
            <Alert className="border-transparent bg-fail-surface text-fail">
              <AlertDescription className="text-fail">{error}</AlertDescription>
            </Alert>
          )}
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => close(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={busy || !text.trim() || !setup.role}>
              {busy ? "Auditing..." : "Run the audit"}
            </Button>
          </DialogFooter>
        </form>
        {saved.length > 0 && (
          <div className="border-t pt-4">
            <p className="text-sm font-medium">Saved audits</p>
            <ul className="mt-2 flex max-h-40 flex-col gap-1 overflow-y-auto">
              {saved.map((item) => (
                <li key={item.id}>
                  <Button variant="ghost" className="w-full justify-between font-normal" disabled={busy} onClick={() => void open(item.id).then(done)}>
                    <span className="truncate">{item.name}</span>
                    <span className="text-xs text-muted-foreground">
                      Bracket {item.bracket} · {new Date(item.updated * 1000).toLocaleDateString()}
                    </span>
                  </Button>
                </li>
              ))}
            </ul>
          </div>
        )}
      </DialogContent>
    </Dialog>
  )
}
