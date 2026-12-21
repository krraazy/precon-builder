import { coverOf, type TestCard } from "./deal"
import { useTable } from "./store"

/** What a Test Deck button calls: opens the new game screen with that deck in Player 1's seat, ready to start or to
 *  add opponents to, and opens the Playtest section. */
export function usePlaytest() {
  const openSetup = useTable((s) => s.openSetup)
  return {
    test: (deck: string, list: TestCard[]) => {
      openSetup([{ key: "test", name: deck, image: coverOf(list), cards: list }])
      window.location.hash = "playtest"
    },
  }
}
