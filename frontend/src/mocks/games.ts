// The game Game Logs shows when the app can't be reached (the hosted preview): a short solo game in the playtest
// table's own words, written by hand on 2026-12-21. Its `facts` and `sampleDecks` are what the app itself counted
// from it (pcb/gamefacts.py), pasted here: nothing in them was written by hand.
import type { DeckFacts, SavedGame } from "@/api/games";
import type { LogNote } from "@/screens/playtest/types";

const line = (turn: number, text: string, ev?: LogNote[]) => ({
  turn,
  seat: "s1",
  text,
  ...(ev ? { ev } : {}),
});

export const sampleGames: SavedGame[] = [
  {
    id: "sample-game",
    started: 1797800000,
    saved: 1797801500,
    turns: 5,
    lines: 17,
    title: "Anowon, the Ruin Thief",
    rules: { life: 40, mulligan: "commander" },
    seats: [
      {
        id: "s1",
        player: "Player 1",
        deck: "Anowon, the Ruin Thief",
        commander: "Anowon, the Ruin Thief",
        life: 40,
      },
    ],
    log: [
      line(1, "Mulligan: shuffled 7 cards back and drew 7", [
        { k: "mulligan", opening: true },
      ]),
      line(1, "Kept 7 cards", [{ k: "keep", n: 7, bottom: 0 }]),
      line(1, "Island to the battlefield from hand", [
        { k: "play", card: "Island", land: true, from: "hand" },
      ]),
      line(1, "Sol Ring to the battlefield from hand", [
        { k: "play", card: "Sol Ring", from: "hand", mv: 1 },
      ]),
      line(2, "Turn 2 begins, untapped, drew a card", [{ k: "turn" }]),
      line(2, "Swamp to the battlefield from hand", [
        { k: "play", card: "Swamp", land: true, from: "hand" },
      ]),
      line(2, "Tapped 3 cards"),
      line(2, "Zulaport Duelist to the battlefield from hand", [
        { k: "play", card: "Zulaport Duelist", from: "hand", mv: 1 },
      ]),
      line(3, "Turn 3 begins, untapped, drew a card", [{ k: "turn" }]),
      line(3, "Island to the battlefield from hand", [
        { k: "play", card: "Island", land: true, from: "hand" },
      ]),
      line(
        3,
        "Anowon, the Ruin Thief to the battlefield from the command zone",
        [
          {
            k: "play",
            card: "Anowon, the Ruin Thief",
            from: "command",
            mv: 4,
            cmd: true,
          },
        ],
      ),
      line(4, "Turn 4 begins, untapped, drew a card", [{ k: "turn" }]),
      line(4, "Milled Brainstorm, Soaring Thought-Thief"),
      line(4, "Soaring Thought-Thief to the battlefield from hand", [
        { k: "play", card: "Soaring Thought-Thief", from: "hand", mv: 2 },
      ]),
      line(5, "Turn 5 begins, untapped, drew a card", [{ k: "turn" }]),
      line(5, "Swamp to the battlefield from hand", [
        { k: "play", card: "Swamp", land: true, from: "hand" },
      ]),
      line(5, "Notorious Throng to the graveyard from hand", [
        { k: "cast", card: "Notorious Throng", mv: 4 },
      ]),
    ],
    facts: {
      counted: true,
      seats: [
        {
          id: "s1",
          deck: "Anowon, the Ruin Thief",
          mulligans: 1,
          commander: [3],
          flags: { mulligan: true, missed_land: true, slow_start: false },
          facts: [
            { label: "Opening hand", value: "Kept 7 cards after 1 mulligan" },
            {
              label: "Land drops, first four turns",
              value: "None played on turn 4",
            },
            { label: "Lands played from hand", value: "4 over 5 turns" },
            { label: "First card besides a land", value: "Turn 1: Sol Ring" },
            { label: "Commander", value: "From the command zone on turn 3" },
          ],
          moments: [
            { turn: 1, key: "mulligan", text: "Took 1 mulligan" },
            { turn: 4, key: "missed_land", text: "No land played from hand" },
          ],
          checks: [],
          turns: [
            { turn: 1, lands: ["Island"], plays: ["Sol Ring"] },
            { turn: 2, lands: ["Swamp"], plays: ["Zulaport Duelist"] },
            { turn: 3, lands: ["Island"], plays: ["Anowon, the Ruin Thief"] },
            { turn: 4, lands: [], plays: ["Soaring Thought-Thief"] },
            { turn: 5, lands: ["Swamp"], plays: ["Notorious Throng"] },
          ],
        },
      ],
    },
  },
];
export const sampleDecks: DeckFacts[] = [
  {
    deck: "Anowon, the Ruin Thief",
    games: 1,
    audit: null,
    saved: null,
    counters: [
      { key: "mulligan", label: "Took a mulligan", n: 1, of: 1, check: [] },
      {
        key: "missed_land",
        label: "Missed a land drop in the first four turns",
        n: 1,
        of: 1,
        check: [],
      },
      {
        key: "slow_start",
        label: "No card played besides lands by turn 3",
        n: 0,
        of: 1,
        check: [],
      },
    ],
    commander: { turns: [3], of: 1 },
    last: [
      {
        id: "sample-game",
        started: 1797800000,
        flags: [
          "Took a mulligan",
          "Missed a land drop in the first four turns",
        ],
      },
    ],
  },
];
