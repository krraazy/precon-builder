/** A question that needs a number of cards before it can be done. */
export type Asking = "draw" | "top" | "bottom" | "graveyard" | "exile" | "exileDown"

export const ASK: Record<Asking, { title: string; label: string }> = {
  draw: { title: "Draw X Cards", label: "Number of cards to draw" },
  top: { title: "View Top X Cards", label: "Number of cards to view" },
  bottom: { title: "View Bottom X Cards", label: "Number of cards to view" },
  graveyard: { title: "Move Top X Cards to Graveyard", label: "Number of cards to move" },
  exile: { title: "Move Top X Cards to Exile", label: "Number of cards to move" },
  exileDown: { title: "Move Top X Cards to Exile Face Down", label: "Number of cards to move" },
}
