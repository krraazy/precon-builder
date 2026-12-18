import { ClipboardCheck, Compass, History, Layers, type LucideIcon } from "lucide-react"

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

export const DECK_TABS = ["Overview", "Decklist", "Curve & Stats", "Cuts & Swaps", "Combos", "Playtest"]

export const SECTIONS: Section[] = [
  // An open deck. The deck list page comes later; for now Decks opens the sample deck.
  { id: "decks", label: "Decks", icon: Layers, title: "Anowon, the Ruin Thief", tabs: DECK_TABS, start: "Decklist" },
  { id: "audit", label: "Deck Audit", icon: ClipboardCheck, title: "Anowon, the Ruin Thief", tabs: ["Overview", "Curve", "Cards", "Checks"] },
  { id: "cards", label: "Card Search & Recs", icon: Compass, title: "Card Search & Recs", tabs: ["Search", "Recommendations"] },
  { id: "games", label: "Game Logs", icon: History, title: "Game Logs", tabs: ["All games", "By deck", "By pod"] },
]
