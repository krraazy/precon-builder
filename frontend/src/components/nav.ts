import { ClipboardCheck, Compass, History, Layers, Swords, type LucideIcon } from "lucide-react"

export type Section = {
  id: string
  label: string
  icon: LucideIcon
  /** What the header shows while this section is open. Placeholder text until the screens exist. */
  title: string
  tabs: string[]
  /** The tab that is open first, when it isn't the first one. */
  start?: string
}

// Only the tabs that are built. Overview and Combos come back when they have a screen; Cuts & Swaps belongs to the
// audit (no suggestions in the builder).
export const DECK_TABS = ["Decklist", "Curve & Stats"]

export const SECTIONS: Section[] = [
  // Every deck the player has (#decks). Opening one (#deck) shows it in the builder, with the deck tabs.
  { id: "decks", label: "My Decks", icon: Layers, title: "My Decks", tabs: [] },
  { id: "audit", label: "Deck Audit", icon: ClipboardCheck, title: "Anowon, the Ruin Thief", tabs: ["Overview", "Curve", "Cards", "Checks"] },
  // The playtest table takes the whole window: it has no tabs of its own.
  { id: "playtest", label: "Playtest", icon: Swords, title: "Playtest", tabs: ["Table"] },
  { id: "cards", label: "Card Search & Recs", icon: Compass, title: "Card Search & Recs", tabs: ["Search", "Recommendations"] },
  { id: "games", label: "Game Logs", icon: History, title: "Game Logs", tabs: ["All games", "By deck", "By pod"] },
]
