// The game Game Logs shows when the app can't be reached (the hosted preview): a short solo game in the playtest
// table's own words, written by hand on 2026-12-21.
import type { SavedGame } from "@/api/games"

const line = (turn: number, text: string) => ({ turn, seat: "s1", text })

export const sampleGames: SavedGame[] = [
  {
    id: "sample-game",
    started: 1797800000,
    saved: 1797801500,
    turns: 5,
    lines: 17,
    title: "Anowon, the Ruin Thief",
    rules: { life: 40, mulligan: "commander" },
    seats: [{ id: "s1", player: "Player 1", deck: "Anowon, the Ruin Thief", commander: "Anowon, the Ruin Thief", life: 40 }],
    log: [
      line(1, "Mulligan: shuffled 7 cards back and drew 7"),
      line(1, "Kept 7 cards"),
      line(1, "Island to the battlefield from hand"),
      line(1, "Sol Ring to the battlefield from hand"),
      line(2, "Turn 2 begins, untapped, drew a card"),
      line(2, "Swamp to the battlefield from hand"),
      line(2, "Tapped 3 cards"),
      line(2, "Zulaport Duelist to the battlefield from hand"),
      line(3, "Turn 3 begins, untapped, drew a card"),
      line(3, "Island to the battlefield from hand"),
      line(3, "Anowon, the Ruin Thief to the battlefield from the command zone"),
      line(4, "Turn 4 begins, untapped, drew a card"),
      line(4, "Milled Brainstorm, Soaring Thought-Thief"),
      line(4, "Soaring Thought-Thief to the battlefield from hand"),
      line(5, "Turn 5 begins, untapped, drew a card"),
      line(5, "Swamp to the battlefield from hand"),
      line(5, "Notorious Throng to the graveyard from hand"),
    ],
  },
]
