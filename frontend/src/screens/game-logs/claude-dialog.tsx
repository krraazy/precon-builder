import { useEffect, useState } from "react"

import { accountApi } from "@/api/account"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useAccount } from "@/screens/account/account-context"

/** "Talk this game through with Claude" isn't built. The button only tells the app that somebody wanted it, and
 *  offers a place on the waitlist: whether it gets built depends on how many players ask. */
export function ClaudeDialog({ game, live, onClose }: { game: string; live: boolean; onClose: () => void }) {
  const { me, setWaiting } = useAccount()
  const [email, setEmail] = useState(me?.account?.email ?? "")
  const [waiting, setLocal] = useState<string | null>(me?.waiting ?? null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState("")

  // Opening this is the click the launch plan counts. The sample game counts nothing.
  useEffect(() => {
    if (!live) return
    accountApi
      .claudeButton()
      .then((r) => setLocal(r.waiting))
      .catch(() => undefined)
  }, [live])

  const done = (r: { waiting: string | null }) => {
    setLocal(r.waiting)
    setWaiting(r.waiting)
  }
  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Talk this game through with Claude</DialogTitle>
          <DialogDescription>
            This isn't built yet. The idea: Claude reads this game's log beside your deck, says what it notices and asks you about it. You explain your thinking, and every
            decision stays yours. No grades and no scores.
          </DialogDescription>
        </DialogHeader>
        {error && (
          <Alert className="border-transparent bg-fail-surface">
            <AlertTitle className="text-fail">That didn't work</AlertTitle>
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}
        {waiting ? (
          <>
            <p className="text-sm">You're on the list. We'll email {waiting} when it opens.</p>
            <DialogFooter>
              <Button
                variant="outline"
                disabled={busy}
                onClick={() => {
                  setBusy(true)
                  accountApi
                    .leave()
                    .then(done)
                    .catch((e: unknown) => setError(e instanceof Error ? e.message : "Something went wrong."))
                    .finally(() => setBusy(false))
                }}
              >
                Take me off the list
              </Button>
              <Button onClick={onClose}>Close</Button>
            </DialogFooter>
          </>
        ) : (
          <form
            className="flex flex-col gap-4"
            onSubmit={(event) => {
              event.preventDefault()
              setBusy(true)
              setError("")
              accountApi
                .join(email, game)
                .then(done)
                .catch((e: unknown) => setError(e instanceof Error ? e.message : "Something went wrong."))
                .finally(() => setBusy(false))
            }}
          >
            <div className="flex flex-col gap-2">
              <Label htmlFor="waitlist-email">Email</Label>
              <Input id="waitlist-email" type="email" autoComplete="email" placeholder="you@example.com" value={email} onChange={(e) => setEmail(e.target.value)} disabled={!live} />
              <p className="text-xs text-muted-foreground">
                {live ? "Want it? Join the list and we'll email you once, when it opens. Enough players asking is what gets it built." : "This is the sample game: the list opens once the One Shot app is running."}
              </p>
            </div>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={onClose}>
                Not now
              </Button>
              <Button type="submit" disabled={!live || busy || !email.trim()}>
                Join the waitlist
              </Button>
            </DialogFooter>
          </form>
        )}
      </DialogContent>
    </Dialog>
  )
}
