import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react"

import { accountApi, type Me } from "@/api/account"

type AccountState = {
  /** Who the app says this browser is; none while the app can't be reached (the hosted preview). */
  me: Me | null
  /** The account dialog. */
  open: boolean
  show: (open: boolean) => void
  /** What went wrong with the sign-in link that was just opened. */
  linkError: string
  refresh: () => Promise<void>
  /** After signing in, out or deleting: the page starts over, so every list is read again as the new person. */
  restart: () => void
  setWaiting: (email: string | null) => void
}

const AccountContext = createContext<AccountState | null>(null)
const LINK = /^#signin=([\w-]+)$/

/** Who is signed in. A sign-in link opens the app at #signin=...: the token is used once, then the page starts over. */
export function AccountProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null>(null)
  const [open, setOpen] = useState(false)
  const [linkError, setLinkError] = useState("")

  const refresh = useCallback(async () => {
    try {
      setMe(await accountApi.me())
    } catch {
      setMe(null)
    }
  }, [])

  const restart = useCallback(() => {
    window.location.hash = "decks"
    window.location.reload()
  }, [])

  useEffect(() => {
    // A sign-in link opened in a new tab loads the app at #signin=...; pasted into a tab that already shows the app
    // it only changes the address, so both are watched.
    const signIn = () => {
      const token = LINK.exec(window.location.hash)?.[1]
      if (!token) return false
      // Take the token out of the address at once, so it isn't kept in the history or sent again on a reload.
      window.history.replaceState(null, "", "#decks")
      accountApi
        .verify(token)
        .then(restart)
        .catch((e: unknown) => {
          setLinkError(e instanceof Error ? e.message : "That sign-in link didn't work.")
          setOpen(true)
          void refresh()
        })
      return true
    }
    if (!signIn()) void refresh()
    window.addEventListener("hashchange", signIn)
    return () => window.removeEventListener("hashchange", signIn)
  }, [refresh, restart])

  const value = useMemo<AccountState>(
    () => ({ me, open, show: setOpen, linkError, refresh, restart, setWaiting: (waiting) => setMe((m) => (m ? { ...m, waiting } : m)) }),
    [me, open, linkError, refresh, restart],
  )
  return <AccountContext.Provider value={value}>{children}</AccountContext.Provider>
}

export function useAccount() {
  const value = useContext(AccountContext)
  if (!value) throw new Error("useAccount needs an AccountProvider above it")
  return value
}
