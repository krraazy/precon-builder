import { ClipboardCheck, Compass, History, Layers, type LucideIcon } from "lucide-react"

export type Section = {
  id: string
  label: string
  icon: LucideIcon
  /** What the header shows while this section is open. Placeholder text until the screens exist. */
  title: string
  tabs: string[]
}

export const SECTIONS: Section[] = [
  { id: "decks", label: "Decks", icon: Layers, title: "Decks", tabs: ["All decks", "Starred", "Imported"] },
  {
    id: "audit",
    label: "Deck Audit",
    icon: ClipboardCheck,
    title: "Anowon, the Ruin Thief",
    tabs: ["Overview", "Decklist", "Curve & Stats", "Cuts & Swaps", "Combos"],
  },
  { id: "cards", label: "Card Search & Recs", icon: Compass, title: "Card Search & Recs", tabs: ["Search", "Recommendations"] },
  { id: "games", label: "Game Logs", icon: History, title: "Game Logs", tabs: ["All games", "By deck", "By pod"] },
]
