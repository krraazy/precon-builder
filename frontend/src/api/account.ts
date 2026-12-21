// Accounts (pcb/accounts.py through app.py's /api/me and /api/auth routes). Nobody needs one: a visitor who saves
// something is a guest, and signing in by email link moves what they saved into their account.
import { api } from "./client"

export type Me = {
  /** The signed-in account, or none. */
  account: { email: string } | null
  /** This browser saved something without an account: it is kept under a guest id. */
  guest: boolean
  /** The app serves other people (false on the player's own machine). */
  public: boolean
  /** A sign-in link can be had here. */
  mail: boolean
  /** The address on the waitlist for the Claude conversation, when this player joined it. */
  waiting: string | null
}

export const accountApi = {
  me: () => api<Me>("/api/me"),
  /** Emails the link. On the player's own machine with no mail set up, the link comes straight back. */
  link: (email: string) => api<{ sent: boolean; link?: string }>("/api/auth/link", { email }),
  verify: (token: string) => api<Me>("/api/auth/verify", { token }),
  signOut: () => api<Me>("/api/auth/signout", {}),
  remove: (confirm: string) => api<Me>("/api/auth/delete", { confirm }),
  /** "Talk this game through with Claude" was pressed: the app counts it and says whether this player is waiting. */
  claudeButton: () => api<{ waiting: string | null }>("/api/claude/button", {}),
  join: (email: string, game?: string) => api<{ waiting: string | null }>("/api/waitlist/join", { email, game }),
  leave: () => api<{ waiting: string | null }>("/api/waitlist/leave", {}),
}
