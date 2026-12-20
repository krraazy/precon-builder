import { deal, type TestCard } from "./deal"
import { useTable } from "./store"

/** What a Test Deck button calls: deals that deck onto the table and opens the Playtest section. */
export function usePlaytest() {
  const load = useTable((s) => s.load)
  return {
    test: (deck: string, list: TestCard[]) => {
      load(deal(deck, list))
      window.location.hash = "playtest"
    },
  }
}
