import { useState } from "react"

import { accountApi } from "@/api/account"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"

import { useAccount } from "./account-context"

const said = (e: unknown) => (e instanceof Error ? e.message : "Something went wrong.")

function Problem({ text }: { text: string }) {
  return (
    <Alert className="border-transparent bg-fail-surface">
      <AlertTitle className="text-fail">That didn't work</AlertTitle>
      <AlertDescription>{text}</AlertDescription>
    </Alert>
  )
}

/** Signed out: ask for an email link. Nothing here is needed to build, audit or playtest. */
function SignIn({ onClose }: { onClose: () => void }) {
  const { me, linkError } = useAccount()
  const [email, setEmail] = useState("")
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(linkError)
  const [sent, setSent] = useState<{ link?: string } | null>(null)

  if (sent) {
    return (
      <>
        <DialogHeader>
          <DialogTitle>{sent.link ? "Your sign-in link" : "Check your email"}</DialogTitle>
          <DialogDescription>
            {sent.link
              ? "This copy of One Shot runs on your own machine and has no email set up, so here is the link itself. It works once, for 15 minutes."
              : `A sign-in link is on its way to ${email}. It works once, for 15 minutes. Open it in this browser to bring along what you saved here.`}
          </DialogDescription>
        </DialogHeader>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            Close
          </Button>
          {sent.link && (
            <Button
              // The app watches the address: going to the link signs in and starts the page over.
              onClick={() => (window.location.href = sent.link as string)}
            >
              Sign in
            </Button>
          )}
        </DialogFooter>
      </>
    )
  }
  return (
    <>
      <DialogHeader>
        <DialogTitle>Sign in</DialogTitle>
        <DialogDescription>
          You don't need an account to build, audit or playtest. Signing in keeps your decks and game logs with you on any device.
          {me?.guest ? " What you saved in this browser moves into your account." : ""}
        </DialogDescription>
      </DialogHeader>
      {error && <Problem text={error} />}
      {me && !me.mail ? (
        <Alert>
          <AlertTitle>Signing in isn't set up here yet</AlertTitle>
          <AlertDescription>Everything still works without an account, and what you save stays in this browser.</AlertDescription>
        </Alert>
      ) : (
        <form
          className="flex flex-col gap-4"
          onSubmit={(event) => {
            event.preventDefault()
            setBusy(true)
            setError("")
            accountApi
              .link(email)
              .then(setSent)
              .catch((e: unknown) => setError(said(e)))
              .finally(() => setBusy(false))
          }}
        >
          <div className="flex flex-col gap-2">
            <Label htmlFor="account-email">Email</Label>
            <Input id="account-email" type="email" autoComplete="email" placeholder="you@example.com" value={email} onChange={(e) => setEmail(e.target.value)} />
            <p className="text-xs text-muted-foreground">We email you a link. There is no password. Your address is used to sign you in and for nothing else.</p>
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={onClose}>
              Not now
            </Button>
            <Button type="submit" disabled={busy || !email.trim()}>
              Email me a link
            </Button>
          </DialogFooter>
        </form>
      )}
    </>
  )
}

/** Signed in: the address, Sign out, and deleting the account for good. */
function Account({ email, onClose }: { email: string; onClose: () => void }) {
  const { restart } = useAccount()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState("")
  const [deleting, setDeleting] = useState(false)
  const [typed, setTyped] = useState("")
  const run = (call: () => Promise<unknown>) => {
    setBusy(true)
    setError("")
    call()
      .then(restart)
      .catch((e: unknown) => {
        setError(said(e))
        setBusy(false)
      })
  }

  if (deleting) {
    return (
      <>
        <DialogHeader>
          <DialogTitle>Delete your account?</DialogTitle>
          <DialogDescription>Your decks, audits, game logs and answers about cards are gone for good, on every device. Type {email} to delete them.</DialogDescription>
        </DialogHeader>
        {error && <Problem text={error} />}
        <form
          className="flex flex-col gap-4"
          onSubmit={(event) => {
            event.preventDefault()
            run(() => accountApi.remove(typed))
          }}
        >
          <Input aria-label="Your email address" autoComplete="off" value={typed} onChange={(e) => setTyped(e.target.value)} />
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setDeleting(false)}>
              Keep it
            </Button>
            <Button type="submit" variant="outline" className="text-fail" disabled={busy || typed.trim().toLowerCase() !== email}>
              Delete the account
            </Button>
          </DialogFooter>
        </form>
      </>
    )
  }
  return (
    <>
      <DialogHeader>
        <DialogTitle>Your account</DialogTitle>
        <DialogDescription>Signed in as {email}. Your decks, audits and game logs are kept with this account.</DialogDescription>
      </DialogHeader>
      {error && <Problem text={error} />}
      <p className="text-sm text-muted-foreground">One Shot keeps your email address, your decks and audits, your game logs and your answers about cards. Deleting the account removes all of it.</p>
      <DialogFooter className="sm:justify-between">
        <Button variant="ghost" className="text-fail" disabled={busy} onClick={() => setDeleting(true)}>
          Delete account
        </Button>
        <div className="flex flex-col-reverse gap-2 sm:flex-row">
          <Button variant="outline" onClick={onClose}>
            Close
          </Button>
          <Button disabled={busy} onClick={() => run(accountApi.signOut)}>
            Sign out
          </Button>
        </div>
      </DialogFooter>
    </>
  )
}

export function AccountDialog() {
  const { me, open, show, linkError } = useAccount()
  const close = () => show(false)
  return (
    <Dialog open={open} onOpenChange={show}>
      <DialogContent className="sm:max-w-md">{me?.account ? <Account email={me.account.email} onClose={close} /> : <SignIn key={linkError} onClose={close} />}</DialogContent>
    </Dialog>
  )
}
