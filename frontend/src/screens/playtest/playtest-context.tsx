import { createContext, useContext, useMemo, useState, type ReactNode } from "react"

import { game as sample } from "@/mocks/game"

import { deal, type TestCard } from "./deal"
import type { Game } from "./types"

type PlaytestState = {
  /** The game on the table: the deck sent by a Test Deck button, or the sample game until one is. */
  game: Game
  /** Deals this deck and opens the Playtest section. */
  test: (deck: string, list: TestCard[]) => void
}

const PlaytestContext = createContext<PlaytestState | null>(null)

export function PlaytestProvider({ children }: { children: ReactNode }) {
  const [dealt, setDealt] = useState<Game | null>(null)
  const value = useMemo<PlaytestState>(
    () => ({
      game: dealt ?? sample,
      test: (deck, list) => {
        setDealt(deal(deck, list))
        window.location.hash = "playtest"
      },
    }),
    [dealt],
  )
  return <PlaytestContext.Provider value={value}>{children}</PlaytestContext.Provider>
}

export function usePlaytest() {
  const state = useContext(PlaytestContext)
  if (!state) throw new Error("usePlaytest needs a PlaytestProvider")
  return state
}
