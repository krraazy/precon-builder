// More of the same real audit as audit.ts (2026-12-18, POST /api/audit/start), for the parts of the Core Engine primer the
// first static screen left out: how the audit was set up, where each target comes from, the curve, the bracket rules,
// cards to confirm and the stress tests. Static mock data: no screen reads the API yet.
import type { Status } from "./audit"

export type DetailMetric = { key: string; label: string; value: string; aim: string; status: Status; said: string; why: string[]; odds: string; note: string; cards: number }
export type Zone = { span: string; have: string; aim: string; status: Status }
export type AuditDetail = {
  dials: { profile?: string; roleKey?: string; primer: string; commanderCost: number; role: string; style: string; bracket: number; bracketName: string; winTurn: string; module: string; turns: { turn: string; do: string }[] }
  detail: Record<string, { why: string[]; note: string; odds: string; zones: Zone[] }>
  also: Record<string, DetailMetric[]>
  curve: { piles: { mv: string; have: number; ideal: number; crowded: boolean }[]; notes: DetailMetric[] }
  rules: DetailMetric[]
  brackets: { key: string; label: string; have: string; aims: string[]; off: boolean[] }[]
  confirm: { name: string; decides: boolean; ask: string; why: string; jobKey?: string }[]
  tests: { key: string; title: string; question: string; numbers: { label: string; value: string; aim: string }[]; result?: "holds" | "fails" | null }[]
}

export const auditDetail: AuditDetail = {
 "dials": {
  "primer": "3.1",
  "commanderCost": 4,
  "role": "The deck needs your commander in play",
  "style": "Wins with an engine or a theme",
  "bracket": 3,
  "bracketName": "Clash",
  "winTurn": "7 to 8",
  "module": "None attached",
  "turns": [
   {
    "turn": "Turn 2",
    "do": "Play a two-mana ramp card."
   },
   {
    "turn": "Turn 3",
    "do": "Cast your commander a turn early."
   }
  ]
 },
 "detail": {
  "ramp": {
   "why": [
    "The deck wins with an engine or a theme"
   ],
   "note": "",
   "odds": "",
   "zones": [
    {
     "span": "1 to 2 mana",
     "have": "6",
     "aim": "8 or more",
     "status": "low"
    },
    {
     "span": "3 mana or more",
     "have": "1",
     "aim": "2 to 4",
     "status": "low"
    }
   ]
  },
  "ramp_early": {
   "why": [
    "The deck wins with an engine or a theme",
    "Never below 8"
   ],
   "note": "",
   "odds": "44.4% to hold one by turn 2",
   "zones": []
  },
  "ramp_scaling": {
   "why": [
    "The deck wins with an engine or a theme"
   ],
   "note": "",
   "odds": "",
   "zones": []
  },
  "two_mana_rocks": {
   "why": [],
   "note": "",
   "odds": "",
   "zones": []
  },
  "ramp_explosive": {
   "why": [
    "The deck wins with an engine or a theme",
    "Bracket 3"
   ],
   "note": "",
   "odds": "",
   "zones": []
  },
  "card_advantage": {
   "why": [
    "The deck wins with an engine or a theme"
   ],
   "note": "",
   "odds": "",
   "zones": [
    {
     "span": "1 to 3 mana",
     "have": "5",
     "aim": "7 to 9",
     "status": "low"
    },
    {
     "span": "4 mana or more",
     "have": "5",
     "aim": "3 to 5",
     "status": "ok"
    }
   ]
  },
  "ca_engine": {
   "why": [
    "The deck wins with an engine or a theme"
   ],
   "note": "",
   "odds": "",
   "zones": []
  },
  "ca_independent": {
   "why": [
    "The deck wins with an engine or a theme"
   ],
   "note": "",
   "odds": "",
   "zones": []
  },
  "ca_rebuild": {
   "why": [
    "The deck wins with an engine or a theme"
   ],
   "note": "",
   "odds": "",
   "zones": []
  },
  "ca_cheap": {
   "why": [
    "The deck wins with an engine or a theme"
   ],
   "note": "",
   "odds": "",
   "zones": []
  },
  "ca_big": {
   "why": [
    "The deck wins with an engine or a theme"
   ],
   "note": "",
   "odds": "",
   "zones": []
  },
  "targeted": {
   "why": [
    "The deck wins with an engine or a theme"
   ],
   "note": "",
   "odds": "70.4% to hold one by turn 5",
   "zones": [
    {
     "span": "1 to 2 mana",
     "have": "56%",
     "aim": "50% or more",
     "status": "ok"
    }
   ]
  },
  "targeted_instant": {
   "why": [
    "The deck wins with an engine or a theme",
    "Bracket 3"
   ],
   "note": "",
   "odds": "",
   "zones": []
  },
  "targeted_artench": {
   "why": [
    "The deck wins with an engine or a theme",
    "Never below 4"
   ],
   "note": "",
   "odds": "",
   "zones": []
  },
  "targeted_land": {
   "why": [
    "Never below 1"
   ],
   "note": "",
   "odds": "",
   "zones": []
  },
  "targeted_graveyard": {
   "why": [
    "Never below 1"
   ],
   "note": "",
   "odds": "",
   "zones": []
  },
  "targeted_catchall": {
   "why": [
    "The deck wins with an engine or a theme"
   ],
   "note": "",
   "odds": "",
   "zones": []
  },
  "targeted_cheap": {
   "why": [
    "The deck wins with an engine or a theme"
   ],
   "note": "",
   "odds": "",
   "zones": []
  },
  "mass": {
   "why": [
    "The deck wins with an engine or a theme"
   ],
   "note": "",
   "odds": "",
   "zones": []
  },
  "resets": {
   "why": [
    "The deck wins with an engine or a theme",
    "Never below 2"
   ],
   "note": "",
   "odds": "",
   "zones": [
    {
     "span": "1 to 4 mana",
     "have": "1",
     "aim": "1 or more",
     "status": "ok"
    }
   ]
  },
  "creature_wipes": {
   "why": [],
   "note": "",
   "odds": "",
   "zones": []
  },
  "resets_cheap": {
   "why": [
    "The deck wins with an engine or a theme"
   ],
   "note": "",
   "odds": "",
   "zones": []
  },
  "plan": {
   "why": [
    "The deck wins with an engine or a theme",
    "Never below 24"
   ],
   "note": "",
   "odds": "",
   "zones": []
  },
  "protection": {
   "why": [
    "The deck needs your commander in play",
    "The deck wins with an engine or a theme",
    "Bracket 3",
    "Never below 2"
   ],
   "note": "",
   "odds": "",
   "zones": [
    {
     "span": "1 to 3 mana",
     "have": "100%",
     "aim": "70% or more",
     "status": "ok"
    }
   ]
  },
  "recursion": {
   "why": [],
   "note": "",
   "odds": "",
   "zones": []
  },
  "mana_sinks": {
   "why": [],
   "note": "",
   "odds": "",
   "zones": []
  },
  "finishers": {
   "why": [
    "Never below 2"
   ],
   "note": "",
   "odds": "",
   "zones": []
  },
  "closers": {
   "why": [
    "The deck wins with an engine or a theme"
   ],
   "note": "",
   "odds": "",
   "zones": []
  },
  "closers_team": {
   "why": [
    "The deck wins with an engine or a theme"
   ],
   "note": "",
   "odds": "",
   "zones": []
  },
  "two_job": {
   "why": [],
   "note": "",
   "odds": "",
   "zones": []
  },
  "protection_cheap": {
   "why": [],
   "note": "",
   "odds": "",
   "zones": []
  },
  "lands": {
   "why": [
    "The deck wins with an engine or a theme",
    "Never below 36.5"
   ],
   "note": "",
   "odds": "",
   "zones": []
  },
  "taplands": {
   "why": [],
   "note": "",
   "odds": "",
   "zones": []
  },
  "colorless_lands": {
   "why": [],
   "note": "",
   "odds": "",
   "zones": []
  },
  "color_sources": {
   "why": [],
   "note": "For your commander: black 31 of 16, blue 32 of 16.",
   "odds": "",
   "zones": []
  },
  "real_lands_for_mdfcs": {
   "why": [],
   "note": "You run 0 spell-lands.",
   "odds": "",
   "zones": []
  }
 },
 "also": {
  "ramp": [],
  "cards": [
   {
    "key": "ca_cheap",
    "label": "Card advantage at three mana or less",
    "value": "5",
    "aim": "7 to 9",
    "status": "low",
    "said": "too few",
    "why": [
     "The deck wins with an engine or a theme"
    ],
    "odds": "",
    "note": "",
    "cards": 5
   },
   {
    "key": "ca_big",
    "label": "Card advantage at four mana and up",
    "value": "5",
    "aim": "3 to 5",
    "status": "ok",
    "said": "on target",
    "why": [
     "The deck wins with an engine or a theme"
    ],
    "odds": "",
    "note": "",
    "cards": 5
   }
  ],
  "targeted": [
   {
    "key": "targeted_cheap",
    "label": "Removal at one or two mana",
    "value": "56%",
    "aim": "50% or more",
    "status": "ok",
    "said": "on target",
    "why": [
     "The deck wins with an engine or a theme"
    ],
    "odds": "",
    "note": "",
    "cards": 5
   }
  ],
  "mass": [
   {
    "key": "resets_cheap",
    "label": "Full resets at four mana or less",
    "value": "1",
    "aim": "1 or more",
    "status": "ok",
    "said": "on target",
    "why": [
     "The deck wins with an engine or a theme"
    ],
    "odds": "",
    "note": "",
    "cards": 1
   }
  ],
  "plan": [
   {
    "key": "protection_cheap",
    "label": "Protection at three mana or less",
    "value": "100%",
    "aim": "70% or more",
    "status": "ok",
    "said": "on target",
    "why": [],
    "odds": "",
    "note": "",
    "cards": 5
   }
  ],
  "lands": []
 },
 "curve": {
  "piles": [
   {
    "mv": "1",
    "have": 6,
    "ideal": 9,
    "crowded": false
   },
   {
    "mv": "2",
    "have": 27,
    "ideal": 18,
    "crowded": true
   },
   {
    "mv": "3",
    "have": 11,
    "ideal": 15,
    "crowded": false
   },
   {
    "mv": "4",
    "have": 11,
    "ideal": 7,
    "crowded": true
   },
   {
    "mv": "5",
    "have": 3,
    "ideal": 5,
    "crowded": false
   },
   {
    "mv": "6+",
    "have": 3,
    "ideal": 5,
    "crowded": false
   }
  ],
  "notes": [
   {
    "key": "avg_mv",
    "label": "Average mana value",
    "value": "2.85",
    "aim": "2.8 to 3.2",
    "status": "ok",
    "said": "on target",
    "why": [
     "The deck wins with an engine or a theme"
    ],
    "odds": "",
    "note": "",
    "cards": 0
   },
   {
    "key": "share_0_2",
    "label": "Cards at two mana or less",
    "value": "54%",
    "aim": "43 to 49%",
    "status": "high",
    "said": "too many",
    "why": [
     "The deck wins with an engine or a theme"
    ],
    "odds": "",
    "note": "",
    "cards": 33
   },
   {
    "key": "mv_3_4",
    "label": "Cards at three and four mana",
    "value": "22",
    "aim": "up to 30",
    "status": "ok",
    "said": "on target",
    "why": [
     "The deck wins with an engine or a theme"
    ],
    "odds": "",
    "note": "",
    "cards": 22
   },
   {
    "key": "cap_4",
    "label": "Four-mana cards",
    "value": "11",
    "aim": "no target",
    "status": "ok",
    "said": "no target",
    "why": [
     "The deck wins with an engine or a theme",
     "The limit at your commander's cost applies instead"
    ],
    "odds": "",
    "note": "",
    "cards": 11
   },
   {
    "key": "cap_5",
    "label": "Five-mana cards",
    "value": "3",
    "aim": "up to 7",
    "status": "ok",
    "said": "on target",
    "why": [
     "The deck wins with an engine or a theme"
    ],
    "odds": "",
    "note": "",
    "cards": 3
   },
   {
    "key": "cap_6",
    "label": "Cards at six mana and up",
    "value": "3",
    "aim": "up to 5",
    "status": "ok",
    "said": "on target",
    "why": [
     "The deck wins with an engine or a theme"
    ],
    "odds": "",
    "note": "",
    "cards": 3
   },
   {
    "key": "commander_mv_cap",
    "label": "Cards at your commander's cost",
    "value": "11",
    "aim": "up to 7",
    "status": "high",
    "said": "too many",
    "why": [],
    "odds": "",
    "note": "",
    "cards": 11
   },
   {
    "key": "two_mv_peak",
    "label": "Two mana is your tallest bar",
    "value": "yes",
    "aim": "yes",
    "status": "ok",
    "said": "on target",
    "why": [],
    "odds": "",
    "note": "Two mana: 27 cards. Three mana: 11.",
    "cards": 0
   },
   {
    "key": "crowded",
    "label": "Crowded costs",
    "value": "1",
    "aim": "none",
    "status": "high",
    "said": "too many",
    "why": [],
    "odds": "",
    "note": "two mana: 27, ideal 18",
    "cards": 27
   },
   {
    "key": "proactive",
    "label": "Early plays for turns one and two",
    "value": "29",
    "aim": "12 or more",
    "status": "ok",
    "said": "on target",
    "why": [
     "The deck wins with an engine or a theme"
    ],
    "odds": "96.2% to hold one by turn 2",
    "note": "",
    "cards": 29
   }
  ]
 },
 "rules": [
  {
   "key": "tutors",
   "label": "Tutors",
   "value": "0",
   "aim": "1 to 3",
   "status": "low",
   "said": "too few",
   "why": [
    "Bracket 3"
   ],
   "odds": "",
   "note": "",
   "cards": 0
  },
  {
   "key": "size",
   "label": "Cards in the deck",
   "value": "100",
   "aim": "100",
   "status": "ok",
   "said": "on target",
   "why": [],
   "odds": "",
   "note": "",
   "cards": 0
  },
  {
   "key": "singleton",
   "label": "Cards with too many copies",
   "value": "0",
   "aim": "none",
   "status": "ok",
   "said": "on target",
   "why": [],
   "odds": "",
   "note": "",
   "cards": 0
  },
  {
   "key": "color_identity",
   "label": "Cards outside your colors",
   "value": "0",
   "aim": "none",
   "status": "ok",
   "said": "on target",
   "why": [],
   "odds": "",
   "note": "",
   "cards": 0
  },
  {
   "key": "legality",
   "label": "Cards that aren't legal",
   "value": "0",
   "aim": "none",
   "status": "ok",
   "said": "on target",
   "why": [],
   "odds": "",
   "note": "",
   "cards": 0
  },
  {
   "key": "game_changers",
   "label": "Game Changers",
   "value": "0",
   "aim": "up to 3",
   "status": "ok",
   "said": "on target",
   "why": [],
   "odds": "",
   "note": "",
   "cards": 0
  },
  {
   "key": "fast_mana",
   "label": "Fast mana Game Changers",
   "value": "0",
   "aim": "none",
   "status": "ok",
   "said": "on target",
   "why": [],
   "odds": "",
   "note": "",
   "cards": 0
  },
  {
   "key": "two_card_combos",
   "label": "Two-card combos",
   "value": "0",
   "aim": "none",
   "status": "ok",
   "said": "on target",
   "why": [],
   "odds": "",
   "note": "",
   "cards": 0
  },
  {
   "key": "extra_turns",
   "label": "Extra-turn cards",
   "value": "0",
   "aim": "up to 1",
   "status": "ok",
   "said": "on target",
   "why": [],
   "odds": "",
   "note": "",
   "cards": 0
  },
  {
   "key": "land_denial",
   "label": "Cards that deny everyone's lands",
   "value": "0",
   "aim": "none",
   "status": "ok",
   "said": "on target",
   "why": [],
   "odds": "",
   "note": "",
   "cards": 0
  }
 ],
 "brackets": [
  {
   "key": "game_changers",
   "label": "Game Changers",
   "have": "0",
   "aims": [
    "none",
    "none",
    "up to 3",
    "up to 6"
   ],
   "off": [
    false,
    false,
    false,
    false
   ]
  },
  {
   "key": "fast_mana",
   "label": "Fast mana Game Changers",
   "have": "0",
   "aims": [
    "none",
    "none",
    "none",
    "up to 3"
   ],
   "off": [
    false,
    false,
    false,
    false
   ]
  },
  {
   "key": "two_card_combos",
   "label": "Two-card combos",
   "have": "0",
   "aims": [
    "none",
    "none",
    "none",
    "no target"
   ],
   "off": [
    false,
    false,
    false,
    false
   ]
  },
  {
   "key": "extra_turns",
   "label": "Extra-turn cards",
   "have": "0",
   "aims": [
    "up to 1",
    "up to 1",
    "up to 1",
    "no target"
   ],
   "off": [
    false,
    false,
    false,
    false
   ]
  },
  {
   "key": "land_denial",
   "label": "Cards that deny everyone's lands",
   "have": "0",
   "aims": [
    "none",
    "none",
    "none",
    "none"
   ],
   "off": [
    false,
    false,
    false,
    false
   ]
  },
  {
   "key": "tutors",
   "label": "Tutors",
   "have": "0",
   "aims": [
    "0 to 1",
    "0 to 2",
    "1 to 3",
    "3 to 6"
   ],
   "off": [
    false,
    false,
    true,
    true
   ]
  },
  {
   "key": "ramp_explosive",
   "label": "Burst ramp",
   "have": "4",
   "aims": [
    "0 to 1",
    "1 to 3",
    "3 to 4",
    "4 to 6"
   ],
   "off": [
    true,
    true,
    false,
    false
   ]
  }
 ],
 "confirm": [
  {
   "name": "Aetherize",
   "decides": true,
   "ask": "a full reset",
   "why": "clears creatures off opponents' boards"
  },
  {
   "name": "Rankle, Master of Pranks",
   "decides": false,
   "ask": "a table-wide effect",
   "why": "makes every opponent sacrifice"
  },
  {
   "name": "Soul Manipulation",
   "decides": false,
   "ask": "removal",
   "why": "removal is one of its modes"
  },
  {
   "name": "Scytheclaw",
   "decides": false,
   "ask": "a card that wins the game",
   "why": "hurts opponents without attacking"
  }
 ],
 "tests": [
  {
   "key": "stress_1",
   "title": "Opponents go wide and you don't draw a wipe",
   "question": "Can you race with evasion, stall, or reset only their side?",
   "numbers": [
    {
     "label": "Ways to close that help your whole team",
     "value": "2",
     "aim": "4 or more"
    },
    {
     "label": "Table-wide effects",
     "value": "5",
     "aim": "6"
    },
    {
     "label": "Full resets",
     "value": "3",
     "aim": "2 to 4"
    }
   ]
  },
  {
   "key": "stress_2",
   "title": "Your protection is countered and a wipe resolves",
   "question": "Can you rebuild in one or two turns, from recursion or from draw that needs no board?",
   "numbers": [
    {
     "label": "Card advantage that rebuilds after a wipe",
     "value": "0",
     "aim": "2 to 3"
    },
    {
     "label": "Recursion",
     "value": "1",
     "aim": "no target"
    },
    {
     "label": "Card advantage that works on its own",
     "value": "4",
     "aim": "3 to 4"
    }
   ]
  },
  {
   "key": "stress_3",
   "title": "Your commander dies two or three times",
   "question": "Each recast costs two more. Does the rest of the deck still work and win?",
   "numbers": [
    {
     "label": "Ramp",
     "value": "7",
     "aim": "10 to 12"
    },
    {
     "label": "Card advantage that works on its own",
     "value": "4",
     "aim": "3 to 4"
    },
    {
     "label": "Cards that win the game",
     "value": "1",
     "aim": "3 to 4"
    }
   ]
  },
  {
   "key": "stress_4",
   "title": "Your card draw never shows up",
   "question": "On turns 10 to 15, do the cards you draw off the top still do something?",
   "numbers": [
    {
     "label": "Uses for extra mana",
     "value": "6",
     "aim": "3 to 4"
    },
    {
     "label": "Lands when you run spell-lands",
     "value": "38",
     "aim": "no target"
    }
   ]
  },
  {
   "key": "stress_5",
   "title": "Your best engine card is exiled",
   "question": "Recursion can't fetch it. Do about seven cards do the same job?",
   "numbers": [
    {
     "label": "Card advantage from your engine",
     "value": "6",
     "aim": "5 to 6"
    },
    {
     "label": "Ways to close the game",
     "value": "3",
     "aim": "7 to 8"
    }
   ]
  },
  {
   "key": "goldfish_t7",
   "title": "How fast the deck wins with nobody stopping it",
   "question": "Play to the end of turn 7 with realistic combat. Could you win now, or with the right draw next turn?",
   "numbers": [
    {
     "label": "Early plays for turns one and two",
     "value": "29",
     "aim": "12 or more"
    },
    {
     "label": "Fast ramp",
     "value": "6",
     "aim": "8 or more"
    },
    {
     "label": "Ways to close the game",
     "value": "3",
     "aim": "7 to 8"
    }
   ]
  }
 ]
}
