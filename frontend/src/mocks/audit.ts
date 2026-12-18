// Mock data for the static audit screen (Phase 3): a real audit of the sample Anowon deck at Bracket 3, exported once
// on 2026-12-18 from POST /api/audit/start. No screen reads the API yet. The tags on the cards here are the Core
// Engine's own: they belong to the audit, never to the builder.

export type Status = "ok" | "low" | "high"

export type Metric = {
  key: string
  label: string
  value: string
  number: number | null
  aim: string
  low: number | null
  high: number | null
  status: Status
  said: string
  odds: string
}

export type Finding = { key: string; text: string; risk: string; blocks: boolean; kept?: boolean; reason?: string; canKeep?: boolean; canFix?: boolean }

export type AuditCard = { name: string; qty: number; counts: string; mv: number; type: string; tags: string[]; unsure: boolean }

export type Category = {
  key: string
  title: string
  about: string
  main: Metric
  mvTarget: string
  byMv: { mv: string; cards: number }[]
  subs: Metric[]
  findings: Finding[]
  cards: AuditCard[]
}

export const audit: {
  deck: string
  bracket: number
  id?: string
  canUndo?: boolean
  verdict: { signedOff: boolean; headline: string }
  counts: { fix: number; watch: number; confirm: number }
  categories: Category[]
  other: Finding[]
  rules: Metric[]
} = {
  "deck": "Anowon, the Ruin Thief",
  "bracket": 3,
  "verdict": {
    "signedOff": false,
    "headline": "Not signed off yet. 16 things need a fix or your okay."
  },
  "counts": {
    "fix": 16,
    "watch": 5,
    "confirm": 4
  },
  "categories": [
    {
      "key": "ramp",
      "title": "Ramp",
      "about": "Gets your commander and your big turns out early.",
      "main": {
        "key": "ramp",
        "label": "Ramp",
        "value": "7",
        "number": 7.0,
        "aim": "10 to 12",
        "low": 10.0,
        "high": 12.0,
        "status": "low",
        "said": "too few",
        "odds": ""
      },
      "mvTarget": "8 or more at one or two mana, 2 to 4 at three or more.",
      "byMv": [
        {
          "mv": "1",
          "cards": 1
        },
        {
          "mv": "2",
          "cards": 5
        },
        {
          "mv": "3",
          "cards": 1
        },
        {
          "mv": "4",
          "cards": 0
        },
        {
          "mv": "5",
          "cards": 0
        },
        {
          "mv": "6+",
          "cards": 0
        }
      ],
      "subs": [
        {
          "key": "ramp_early",
          "label": "Fast ramp",
          "value": "6",
          "number": 6.0,
          "aim": "8 or more",
          "low": 8.0,
          "high": null,
          "status": "low",
          "said": "too few",
          "odds": "44.4% to hold one by turn 2"
        },
        {
          "key": "ramp_scaling",
          "label": "Scaling ramp",
          "value": "1",
          "number": 1.0,
          "aim": "2 to 4",
          "low": 2.0,
          "high": 4.0,
          "status": "low",
          "said": "too few",
          "odds": ""
        },
        {
          "key": "two_mana_rocks",
          "label": "Two-mana rocks",
          "value": "5",
          "number": 5.0,
          "aim": "no target",
          "low": null,
          "high": null,
          "status": "ok",
          "said": "",
          "odds": ""
        },
        {
          "key": "ramp_explosive",
          "label": "Burst ramp",
          "value": "4",
          "number": 4.0,
          "aim": "3 to 4",
          "low": 3.0,
          "high": 4.0,
          "status": "ok",
          "said": "on target",
          "odds": ""
        }
      ],
      "findings": [
        {
          "key": "ramp",
          "text": "Ramp: you have 7, aim for 10 to 12.",
          "risk": "You'll cast your commander late, after the table is set up.",
          "blocks": true
        },
        {
          "key": "ramp_early",
          "text": "Fast ramp: you have 6, aim for 8 or more.",
          "risk": "You'll cast your commander late, after the table is set up.",
          "blocks": true
        },
        {
          "key": "ramp_scaling",
          "text": "Scaling ramp: you have 1, aim for 2 to 4.",
          "risk": "You'll cast your commander late, after the table is set up.",
          "blocks": true
        }
      ],
      "cards": [
        {
          "name": "Sol Ring",
          "qty": 1,
          "counts": "makes mana at 1 mana",
          "mv": 1,
          "type": "Artifact",
          "tags": [
            "Fast ramp",
            "Early play"
          ],
          "unsure": false
        },
        {
          "name": "Arcane Signet",
          "qty": 1,
          "counts": "makes mana at 2 mana",
          "mv": 2,
          "type": "Artifact",
          "tags": [
            "Fast ramp",
            "Early play"
          ],
          "unsure": false
        },
        {
          "name": "Talisman of Dominance",
          "qty": 1,
          "counts": "makes mana at 2 mana",
          "mv": 2,
          "type": "Artifact",
          "tags": [
            "Fast ramp",
            "Early play"
          ],
          "unsure": false
        },
        {
          "name": "Dimir Signet",
          "qty": 1,
          "counts": "makes mana at 2 mana",
          "mv": 2,
          "type": "Artifact",
          "tags": [
            "Fast ramp",
            "Early play"
          ],
          "unsure": false
        },
        {
          "name": "Mind Stone",
          "qty": 1,
          "counts": "makes mana at 2 mana",
          "mv": 2,
          "type": "Artifact",
          "tags": [
            "Fast ramp",
            "Early play"
          ],
          "unsure": false
        },
        {
          "name": "Commander's Sphere",
          "qty": 1,
          "counts": "makes mana at 3 mana",
          "mv": 3,
          "type": "Artifact",
          "tags": [
            "Scaling ramp"
          ],
          "unsure": false
        },
        {
          "name": "Fellwar Stone",
          "qty": 1,
          "counts": "makes mana at 2 mana",
          "mv": 2,
          "type": "Artifact",
          "tags": [
            "Fast ramp",
            "Early play"
          ],
          "unsure": false
        }
      ]
    },
    {
      "key": "cards",
      "title": "Card advantage",
      "about": "Keeps your hand full after the first few turns.",
      "main": {
        "key": "card_advantage",
        "label": "Card advantage",
        "value": "10",
        "number": 10.0,
        "aim": "12 or more",
        "low": 12.0,
        "high": null,
        "status": "low",
        "said": "too few",
        "odds": ""
      },
      "mvTarget": "About 8 at three mana or less, about 4 at four or more.",
      "byMv": [
        {
          "mv": "1",
          "cards": 0
        },
        {
          "mv": "2",
          "cards": 4
        },
        {
          "mv": "3",
          "cards": 1
        },
        {
          "mv": "4",
          "cards": 5
        },
        {
          "mv": "5",
          "cards": 0
        },
        {
          "mv": "6+",
          "cards": 0
        }
      ],
      "subs": [
        {
          "key": "ca_engine",
          "label": "Card advantage from your engine",
          "value": "6",
          "number": 6.0,
          "aim": "5 to 6",
          "low": 5.0,
          "high": 6.0,
          "status": "ok",
          "said": "on target",
          "odds": ""
        },
        {
          "key": "ca_independent",
          "label": "Card advantage that works on its own",
          "value": "4",
          "number": 4.0,
          "aim": "3 to 4",
          "low": 3.0,
          "high": 4.0,
          "status": "ok",
          "said": "on target",
          "odds": ""
        },
        {
          "key": "ca_rebuild",
          "label": "Card advantage that rebuilds after a wipe",
          "value": "0",
          "number": 0.0,
          "aim": "2 to 3",
          "low": 2.0,
          "high": 3.0,
          "status": "low",
          "said": "too few",
          "odds": ""
        }
      ],
      "findings": [
        {
          "key": "card_advantage",
          "text": "Card advantage: you have 10, aim for 12 or more.",
          "risk": "When the first hand runs out, or a wipe hits, you'll have nothing left to play.",
          "blocks": true
        },
        {
          "key": "ca_rebuild",
          "text": "Card advantage that rebuilds after a wipe: you have 0, aim for 2 to 3.",
          "risk": "When the first hand runs out, or a wipe hits, you'll have nothing left to play.",
          "blocks": true
        },
        {
          "key": "ca_cheap",
          "text": "Card advantage at three mana or less: you have 5, aim for 7 to 9.",
          "risk": "Your card draw will compete with everything else you want to cast.",
          "blocks": true
        }
      ],
      "cards": [
        {
          "name": "Rankle, Master of Pranks",
          "qty": 1,
          "counts": "draws cards again and again on its own",
          "mv": 4,
          "type": "Creature",
          "tags": [
            "Card advantage that works on its own",
            "Table-wide effect",
            "Way to close the game",
            "Closes with your whole team"
          ],
          "unsure": true
        },
        {
          "name": "Sygg, River Cutthroat",
          "qty": 1,
          "counts": "draws cards again and again on its own",
          "mv": 2,
          "type": "Creature",
          "tags": [
            "Card advantage that works on its own",
            "Early play"
          ],
          "unsure": false
        },
        {
          "name": "Ghostly Pilferer",
          "qty": 1,
          "counts": "draws cards again and again on its own",
          "mv": 2,
          "type": "Creature",
          "tags": [
            "Card advantage that works on its own",
            "Early play"
          ],
          "unsure": false
        },
        {
          "name": "Sure-Footed Infiltrator",
          "qty": 1,
          "counts": "draws cards again and again from what your deck does",
          "mv": 4,
          "type": "Creature",
          "tags": [
            "Card advantage from your engine"
          ],
          "unsure": false
        },
        {
          "name": "Military Intelligence",
          "qty": 1,
          "counts": "draws cards again and again from what your deck does",
          "mv": 2,
          "type": "Enchantment",
          "tags": [
            "Card advantage from your engine",
            "Early play"
          ],
          "unsure": false
        },
        {
          "name": "Reconnaissance Mission",
          "qty": 1,
          "counts": "draws cards again and again from what your deck does",
          "mv": 4,
          "type": "Enchantment",
          "tags": [
            "Card advantage from your engine"
          ],
          "unsure": false
        },
        {
          "name": "Distant Melody",
          "qty": 1,
          "counts": "nets 2 cards from what your deck does",
          "mv": 4,
          "type": "Sorcery",
          "tags": [
            "Card advantage from your engine"
          ],
          "unsure": false
        },
        {
          "name": "Bident of Thassa",
          "qty": 1,
          "counts": "draws cards again and again from what your deck does",
          "mv": 4,
          "type": "Artifact",
          "tags": [
            "Card advantage from your engine"
          ],
          "unsure": false
        },
        {
          "name": "Morbid Opportunist",
          "qty": 1,
          "counts": "draws cards again and again from what your deck does",
          "mv": 3,
          "type": "Creature",
          "tags": [
            "Card advantage from your engine"
          ],
          "unsure": false
        },
        {
          "name": "Faerie Mastermind",
          "qty": 1,
          "counts": "draws cards again and again on its own",
          "mv": 2,
          "type": "Creature",
          "tags": [
            "Card advantage that works on its own",
            "Use for extra mana",
            "Early play",
            "Part of the plan"
          ],
          "unsure": false
        }
      ]
    },
    {
      "key": "targeted",
      "title": "Removal",
      "about": "Answers the one card that would beat you.",
      "main": {
        "key": "targeted",
        "label": "Removal",
        "value": "9",
        "number": 9.0,
        "aim": "10 to 12",
        "low": 10.0,
        "high": 12.0,
        "status": "low",
        "said": "too few",
        "odds": "70.4% to hold one by turn 5"
      },
      "mvTarget": "50% or more at one or two mana, and up to 4 catch-alls at three or four.",
      "byMv": [
        {
          "mv": "1",
          "cards": 0
        },
        {
          "mv": "2",
          "cards": 4
        },
        {
          "mv": "3",
          "cards": 2
        },
        {
          "mv": "4",
          "cards": 2
        },
        {
          "mv": "5",
          "cards": 0
        },
        {
          "mv": "6+",
          "cards": 0
        }
      ],
      "subs": [
        {
          "key": "targeted_instant",
          "label": "Removal at instant speed",
          "value": "56%",
          "number": 56.0,
          "aim": "60% or more",
          "low": 60.0,
          "high": null,
          "status": "low",
          "said": "too few",
          "odds": ""
        },
        {
          "key": "targeted_artench",
          "label": "Answers to artifacts and enchantments",
          "value": "3",
          "number": 3.0,
          "aim": "4 or more",
          "low": 4.0,
          "high": null,
          "status": "low",
          "said": "too few",
          "odds": ""
        },
        {
          "key": "targeted_land",
          "label": "Answers to lands",
          "value": "0",
          "number": 0.0,
          "aim": "1 or more",
          "low": 1.0,
          "high": null,
          "status": "low",
          "said": "too few",
          "odds": ""
        },
        {
          "key": "targeted_graveyard",
          "label": "Answers to graveyards",
          "value": "1",
          "number": 1.0,
          "aim": "1 or more",
          "low": 1.0,
          "high": null,
          "status": "ok",
          "said": "on target",
          "odds": ""
        },
        {
          "key": "targeted_catchall",
          "label": "Catch-alls at three or four mana",
          "value": "1",
          "number": 1.0,
          "aim": "up to 4",
          "low": 0,
          "high": 4.0,
          "status": "ok",
          "said": "on target",
          "odds": ""
        }
      ],
      "findings": [
        {
          "key": "targeted",
          "text": "Removal: you have 9, aim for 10 to 12.",
          "risk": "Someone lands a game-winning card and nobody at your seat can answer it.",
          "blocks": true
        },
        {
          "key": "targeted_instant",
          "text": "Removal at instant speed: you have 56%, aim for 60% or more.",
          "risk": "You can only answer threats on your own turn.",
          "blocks": true
        },
        {
          "key": "targeted_artench",
          "text": "Answers to artifacts and enchantments: you have 3, aim for 4 or more.",
          "risk": "An artifact or enchantment engine can run away with the game.",
          "blocks": true
        },
        {
          "key": "targeted_land",
          "text": "Answers to lands: you have 0, aim for 1 or more.",
          "risk": "You can't stop a land that's winning the game.",
          "blocks": true
        }
      ],
      "cards": [
        {
          "name": "Drown in the Loch",
          "qty": 1,
          "counts": "answers one of their cards",
          "mv": 2,
          "type": "Instant",
          "tags": [
            "Removal",
            "Protection",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Grim Hireling",
          "qty": 1,
          "counts": "answers one of their cards",
          "mv": 4,
          "type": "Creature",
          "tags": [
            "Burst ramp",
            "Removal",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Soul Manipulation",
          "qty": 1,
          "counts": "removal is one of its modes",
          "mv": 3,
          "type": "Instant",
          "tags": [
            "Removal",
            "Protection",
            "Recursion",
            "Part of the plan"
          ],
          "unsure": true
        },
        {
          "name": "Feed the Swarm",
          "qty": 1,
          "counts": "answers one of their cards",
          "mv": 2,
          "type": "Sorcery",
          "tags": [
            "Removal",
            "Answers artifacts and enchantments"
          ],
          "unsure": false
        },
        {
          "name": "Counterspell",
          "qty": 1,
          "counts": "answers one of their cards",
          "mv": 2,
          "type": "Instant",
          "tags": [
            "Removal",
            "Protection",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Price of Fame",
          "qty": 1,
          "counts": "answers one of their cards",
          "mv": 4,
          "type": "Instant",
          "tags": [
            "Removal"
          ],
          "unsure": false
        },
        {
          "name": "Brazen Borrower // Petty Theft",
          "qty": 1,
          "counts": "answers one of their cards",
          "mv": 3,
          "type": "Creature",
          "tags": [
            "Removal",
            "Answers artifacts and enchantments"
          ],
          "unsure": false
        },
        {
          "name": "Thieving Skydiver",
          "qty": 1,
          "counts": "takes one of their cards",
          "mv": 2,
          "type": "Creature",
          "tags": [
            "Removal",
            "Answers artifacts and enchantments"
          ],
          "unsure": false
        },
        {
          "name": "Bojuka Bog",
          "qty": 1,
          "counts": "answers one of their cards",
          "mv": 0,
          "type": "Land",
          "tags": [
            "Removal",
            "Answers graveyards"
          ],
          "unsure": false
        }
      ]
    },
    {
      "key": "mass",
      "title": "Table-wide effects",
      "about": "Starts the game over when someone gets too far ahead.",
      "main": {
        "key": "mass",
        "label": "Table-wide effects",
        "value": "5",
        "number": 5.0,
        "aim": "6",
        "low": 6.0,
        "high": 6.0,
        "status": "low",
        "said": "too few",
        "odds": ""
      },
      "mvTarget": "1 or more full reset at four mana or less.",
      "byMv": [
        {
          "mv": "1",
          "cards": 0
        },
        {
          "mv": "2",
          "cards": 0
        },
        {
          "mv": "3",
          "cards": 0
        },
        {
          "mv": "4",
          "cards": 2
        },
        {
          "mv": "5",
          "cards": 0
        },
        {
          "mv": "6+",
          "cards": 3
        }
      ],
      "subs": [
        {
          "key": "resets",
          "label": "Full resets",
          "value": "3",
          "number": 3.0,
          "aim": "2 to 4",
          "low": 2.0,
          "high": 4.0,
          "status": "ok",
          "said": "on target",
          "odds": ""
        },
        {
          "key": "creature_wipes",
          "label": "Creature wipes",
          "value": "2",
          "number": 2.0,
          "aim": "up to 3",
          "low": 0,
          "high": 3.0,
          "status": "ok",
          "said": "on target",
          "odds": ""
        }
      ],
      "findings": [
        {
          "key": "mass",
          "text": "Table-wide effects: you have 5, aim for 6.",
          "risk": "One player fills the board and you can't start the game over.",
          "blocks": true
        }
      ],
      "cards": [
        {
          "name": "Enigma Thief",
          "qty": 1,
          "counts": "answers a card from each opponent",
          "mv": 7,
          "type": "Creature",
          "tags": [
            "Table-wide effect"
          ],
          "unsure": false
        },
        {
          "name": "Rankle, Master of Pranks",
          "qty": 1,
          "counts": "makes every opponent sacrifice",
          "mv": 4,
          "type": "Creature",
          "tags": [
            "Card advantage that works on its own",
            "Table-wide effect",
            "Way to close the game",
            "Closes with your whole team"
          ],
          "unsure": true
        },
        {
          "name": "Aetherize",
          "qty": 1,
          "counts": "clears the table's boards",
          "mv": 4,
          "type": "Instant",
          "tags": [
            "Table-wide effect",
            "Full reset"
          ],
          "unsure": true
        },
        {
          "name": "In Garruk's Wake",
          "qty": 1,
          "counts": "clears the table's boards",
          "mv": 9,
          "type": "Sorcery",
          "tags": [
            "Table-wide effect",
            "Full reset",
            "Creature wipe",
            "Way to close the game"
          ],
          "unsure": false
        },
        {
          "name": "Singularity Rupture",
          "qty": 1,
          "counts": "clears the table's boards",
          "mv": 6,
          "type": "Sorcery",
          "tags": [
            "Table-wide effect",
            "Full reset",
            "Creature wipe"
          ],
          "unsure": false
        }
      ]
    },
    {
      "key": "plan",
      "title": "The plan",
      "about": "What your deck is trying to do, and how it wins.",
      "main": {
        "key": "plan",
        "label": "Cards for the plan",
        "value": "41",
        "number": 41.0,
        "aim": "30 or more",
        "low": 30.0,
        "high": null,
        "status": "ok",
        "said": "on target",
        "odds": ""
      },
      "mvTarget": "No mana value target in the primer.",
      "byMv": [
        {
          "mv": "1",
          "cards": 5
        },
        {
          "mv": "2",
          "cards": 17
        },
        {
          "mv": "3",
          "cards": 8
        },
        {
          "mv": "4",
          "cards": 5
        },
        {
          "mv": "5",
          "cards": 3
        },
        {
          "mv": "6+",
          "cards": 1
        }
      ],
      "subs": [
        {
          "key": "protection",
          "label": "Protection and recursion",
          "value": "5",
          "number": 5.0,
          "aim": "10 to 12",
          "low": 10.0,
          "high": 12.0,
          "status": "low",
          "said": "too few",
          "odds": ""
        },
        {
          "key": "recursion",
          "label": "Recursion",
          "value": "1",
          "number": 1.0,
          "aim": "no target",
          "low": null,
          "high": null,
          "status": "ok",
          "said": "",
          "odds": ""
        },
        {
          "key": "mana_sinks",
          "label": "Uses for extra mana",
          "value": "6",
          "number": 6.0,
          "aim": "3 to 4",
          "low": 3.0,
          "high": 4.0,
          "status": "high",
          "said": "too many",
          "odds": ""
        },
        {
          "key": "finishers",
          "label": "Cards that win the game",
          "value": "1",
          "number": 1.0,
          "aim": "3 to 4",
          "low": 3.0,
          "high": 4.0,
          "status": "low",
          "said": "too few",
          "odds": ""
        },
        {
          "key": "closers",
          "label": "Ways to close the game",
          "value": "3",
          "number": 3.0,
          "aim": "7 to 8",
          "low": 7.0,
          "high": 8.0,
          "status": "low",
          "said": "too few",
          "odds": ""
        },
        {
          "key": "closers_team",
          "label": "Ways to close that help your whole team",
          "value": "2",
          "number": 2.0,
          "aim": "4 or more",
          "low": 4.0,
          "high": null,
          "status": "low",
          "said": "too few",
          "odds": ""
        },
        {
          "key": "two_job",
          "label": "Cards that do two jobs",
          "value": "10",
          "number": 10.0,
          "aim": "7 or more",
          "low": 7.0,
          "high": null,
          "status": "ok",
          "said": "on target",
          "odds": ""
        }
      ],
      "findings": [
        {
          "key": "protection",
          "text": "Protection and recursion: you have 5, aim for 10 to 12.",
          "risk": "The deck does its job less often, and losing one key card hurts more.",
          "blocks": true
        },
        {
          "key": "mana_sinks",
          "text": "Uses for extra mana: you have 6, aim for 3 to 4.",
          "risk": "These cards push out the lands, ramp, and answers that let the plan happen.",
          "blocks": false
        },
        {
          "key": "finishers",
          "text": "Cards that win the game: you have 1, aim for 3 to 4.",
          "risk": "You can build a great board and still not win.",
          "blocks": true
        },
        {
          "key": "closers",
          "text": "Ways to close the game: you have 3, aim for 7 to 8.",
          "risk": "You can build a great board and still not win.",
          "blocks": true
        },
        {
          "key": "closers_team",
          "text": "Ways to close that help your whole team: you have 2, aim for 4 or more.",
          "risk": "One good blocker can hold off your whole board.",
          "blocks": true
        }
      ],
      "cards": [
        {
          "name": "Anowon, the Ruin Thief",
          "qty": 1,
          "counts": "your commander",
          "mv": 4,
          "type": "Creature",
          "tags": [
            "Card advantage from your engine"
          ],
          "unsure": false
        },
        {
          "name": "Frogtosser Banneret",
          "qty": 1,
          "counts": "a card for your theme, not upkeep",
          "mv": 2,
          "type": "Creature",
          "tags": [
            "Early play",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Zareth San, the Trickster",
          "qty": 1,
          "counts": "an ability you can pay for again and again",
          "mv": 5,
          "type": "Creature",
          "tags": [
            "Use for extra mana",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Prosperous Thief",
          "qty": 1,
          "counts": "it keeps making Treasures",
          "mv": 3,
          "type": "Creature",
          "tags": [
            "Burst ramp",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "The Water Crystal",
          "qty": 1,
          "counts": "an ability you can pay for again and again",
          "mv": 4,
          "type": "Artifact",
          "tags": [
            "Use for extra mana",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Mari, the Killing Quill",
          "qty": 1,
          "counts": "a burst of Treasures",
          "mv": 3,
          "type": "Creature",
          "tags": [
            "Burst ramp",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Emrakul's Messenger",
          "qty": 1,
          "counts": "it keeps making Treasures",
          "mv": 2,
          "type": "Creature",
          "tags": [
            "Burst ramp",
            "Early play",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Drown in the Loch",
          "qty": 1,
          "counts": "counters what would hurt you",
          "mv": 2,
          "type": "Instant",
          "tags": [
            "Removal",
            "Protection",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Grim Hireling",
          "qty": 1,
          "counts": "it keeps making Treasures",
          "mv": 4,
          "type": "Creature",
          "tags": [
            "Burst ramp",
            "Removal",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Rankle, Master of Pranks",
          "qty": 1,
          "counts": "hurts opponents without attacking",
          "mv": 4,
          "type": "Creature",
          "tags": [
            "Card advantage that works on its own",
            "Table-wide effect",
            "Way to close the game",
            "Closes with your whole team"
          ],
          "unsure": true
        },
        {
          "name": "Soul Manipulation",
          "qty": 1,
          "counts": "counters what would hurt you",
          "mv": 3,
          "type": "Instant",
          "tags": [
            "Removal",
            "Protection",
            "Recursion",
            "Part of the plan"
          ],
          "unsure": true
        },
        {
          "name": "Counterspell",
          "qty": 1,
          "counts": "counters what would hurt you",
          "mv": 2,
          "type": "Instant",
          "tags": [
            "Removal",
            "Protection",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "In Garruk's Wake",
          "qty": 1,
          "counts": "clears the way for your team",
          "mv": 9,
          "type": "Sorcery",
          "tags": [
            "Table-wide effect",
            "Full reset",
            "Creature wipe",
            "Way to close the game"
          ],
          "unsure": false
        },
        {
          "name": "Merfolk Windrobber",
          "qty": 1,
          "counts": "a card for your theme, not upkeep",
          "mv": 1,
          "type": "Creature",
          "tags": [
            "Early play",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Looter il-Kor",
          "qty": 1,
          "counts": "a card for your theme, not upkeep",
          "mv": 2,
          "type": "Creature",
          "tags": [
            "Early play",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Shoreline Looter",
          "qty": 1,
          "counts": "a card for your theme, not upkeep",
          "mv": 2,
          "type": "Creature",
          "tags": [
            "Early play",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Faerie Mastermind",
          "qty": 1,
          "counts": "an ability you can pay for again and again",
          "mv": 2,
          "type": "Creature",
          "tags": [
            "Card advantage that works on its own",
            "Use for extra mana",
            "Early play",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Swiftfoot Boots",
          "qty": 1,
          "counts": "shields your side",
          "mv": 2,
          "type": "Artifact",
          "tags": [
            "Protection",
            "Early play",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Soaring Thought-Thief",
          "qty": 1,
          "counts": "a card for your theme, not upkeep",
          "mv": 2,
          "type": "Creature",
          "tags": [
            "Early play",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Slither Blade",
          "qty": 1,
          "counts": "a card for your theme, not upkeep",
          "mv": 1,
          "type": "Creature",
          "tags": [
            "Early play",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Oona's Blackguard",
          "qty": 1,
          "counts": "a card for your theme, not upkeep",
          "mv": 2,
          "type": "Creature",
          "tags": [
            "Early play",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Expedition Skulker",
          "qty": 1,
          "counts": "a card for your theme, not upkeep",
          "mv": 2,
          "type": "Creature",
          "tags": [
            "Early play",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Triton Shorestalker",
          "qty": 1,
          "counts": "a card for your theme, not upkeep",
          "mv": 1,
          "type": "Creature",
          "tags": [
            "Early play",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Thieves' Guild Enforcer",
          "qty": 1,
          "counts": "a card for your theme, not upkeep",
          "mv": 1,
          "type": "Creature",
          "tags": [
            "Early play",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Invisible Stalker",
          "qty": 1,
          "counts": "a card for your theme, not upkeep",
          "mv": 2,
          "type": "Creature",
          "tags": [
            "Early play",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Nighthawk Scavenger",
          "qty": 1,
          "counts": "a card for your theme, not upkeep",
          "mv": 3,
          "type": "Creature",
          "tags": [
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Changeling Outcast",
          "qty": 1,
          "counts": "a card for your theme, not upkeep",
          "mv": 1,
          "type": "Creature",
          "tags": [
            "Early play",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Deathcult Rogue",
          "qty": 1,
          "counts": "a card for your theme, not upkeep",
          "mv": 3,
          "type": "Creature",
          "tags": [
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Earwig Squad",
          "qty": 1,
          "counts": "a card for your theme, not upkeep",
          "mv": 5,
          "type": "Creature",
          "tags": [
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Faerie Vandal",
          "qty": 1,
          "counts": "a card for your theme, not upkeep",
          "mv": 2,
          "type": "Creature",
          "tags": [
            "Early play",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Marsh Flitter",
          "qty": 1,
          "counts": "a card for your theme, not upkeep",
          "mv": 4,
          "type": "Creature",
          "tags": [
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Mercurial Spelldancer",
          "qty": 1,
          "counts": "a card for your theme, not upkeep",
          "mv": 2,
          "type": "Creature",
          "tags": [
            "Early play",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Blackblade Reforged",
          "qty": 1,
          "counts": "a card for your theme, not upkeep",
          "mv": 2,
          "type": "Artifact",
          "tags": [
            "Early play",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Whispersteel Dagger",
          "qty": 1,
          "counts": "a card for your theme, not upkeep",
          "mv": 3,
          "type": "Artifact",
          "tags": [
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Cloak and Dagger",
          "qty": 1,
          "counts": "shields your side",
          "mv": 2,
          "type": "Artifact",
          "tags": [
            "Protection",
            "Early play",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Butch DeLoria, Tunnel Snake",
          "qty": 1,
          "counts": "an ability you can pay for again and again",
          "mv": 2,
          "type": "Creature",
          "tags": [
            "Use for extra mana",
            "Early play",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Scytheclaw",
          "qty": 1,
          "counts": "hurts opponents without attacking",
          "mv": 5,
          "type": "Artifact",
          "tags": [
            "Way to close the game",
            "Wins the game",
            "Part of the plan"
          ],
          "unsure": true
        },
        {
          "name": "Bonehoard",
          "qty": 1,
          "counts": "a card for your theme, not upkeep",
          "mv": 4,
          "type": "Artifact",
          "tags": [
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Shadow Stinger",
          "qty": 1,
          "counts": "a card for your theme, not upkeep",
          "mv": 3,
          "type": "Creature",
          "tags": [
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Varragoth, Bloodsky Sire",
          "qty": 1,
          "counts": "an ability you can pay for again and again",
          "mv": 3,
          "type": "Creature",
          "tags": [
            "Use for extra mana",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Rogue's Passage",
          "qty": 1,
          "counts": "an ability you can pay for again and again",
          "mv": 0,
          "type": "Land",
          "tags": [
            "Use for extra mana",
            "Part of the plan"
          ],
          "unsure": false
        }
      ]
    },
    {
      "key": "lands",
      "title": "Lands",
      "about": "Lets you cast your cards on time.",
      "main": {
        "key": "lands",
        "label": "Lands",
        "value": "38",
        "number": 38.0,
        "aim": "37 to 40",
        "low": 37.0,
        "high": 40.0,
        "status": "ok",
        "said": "on target",
        "odds": ""
      },
      "mvTarget": "",
      "byMv": [],
      "subs": [
        {
          "key": "taplands",
          "label": "Lands that enter tapped",
          "value": "7",
          "number": 7.0,
          "aim": "up to 4",
          "low": 0,
          "high": 4.0,
          "status": "high",
          "said": "too many",
          "odds": ""
        },
        {
          "key": "colorless_lands",
          "label": "Lands that make no color",
          "value": "2",
          "number": 2.0,
          "aim": "up to 4",
          "low": 0,
          "high": 4.0,
          "status": "ok",
          "said": "on target",
          "odds": ""
        },
        {
          "key": "color_sources",
          "label": "Colors for your commander",
          "value": "31",
          "number": 31.0,
          "aim": "16 or more",
          "low": 16.0,
          "high": null,
          "status": "ok",
          "said": "on target",
          "odds": ""
        },
        {
          "key": "real_lands_for_mdfcs",
          "label": "Lands when you run spell-lands",
          "value": "38",
          "number": 38.0,
          "aim": "no target",
          "low": null,
          "high": null,
          "status": "ok",
          "said": "",
          "odds": ""
        }
      ],
      "findings": [
        {
          "key": "taplands",
          "text": "Lands that enter tapped: you have 7, aim for up to 4.",
          "risk": "You'll often play a turn behind.",
          "blocks": false
        }
      ],
      "cards": [
        {
          "name": "Command Tower",
          "qty": 1,
          "counts": "a land",
          "mv": 0,
          "type": "Land",
          "tags": [],
          "unsure": false
        },
        {
          "name": "Sunken Hollow",
          "qty": 1,
          "counts": "a land",
          "mv": 0,
          "type": "Land",
          "tags": [],
          "unsure": false
        },
        {
          "name": "Path of Ancestry",
          "qty": 1,
          "counts": "a land",
          "mv": 0,
          "type": "Land",
          "tags": [],
          "unsure": false
        },
        {
          "name": "Exotic Orchard",
          "qty": 1,
          "counts": "a land",
          "mv": 0,
          "type": "Land",
          "tags": [],
          "unsure": false
        },
        {
          "name": "Evolving Wilds",
          "qty": 1,
          "counts": "a land",
          "mv": 0,
          "type": "Land",
          "tags": [],
          "unsure": false
        },
        {
          "name": "Rogue's Passage",
          "qty": 1,
          "counts": "a land",
          "mv": 0,
          "type": "Land",
          "tags": [
            "Use for extra mana",
            "Part of the plan"
          ],
          "unsure": false
        },
        {
          "name": "Drowned Catacomb",
          "qty": 1,
          "counts": "a land",
          "mv": 0,
          "type": "Land",
          "tags": [],
          "unsure": false
        },
        {
          "name": "Dimir Aqueduct",
          "qty": 1,
          "counts": "a land",
          "mv": 0,
          "type": "Land",
          "tags": [],
          "unsure": false
        },
        {
          "name": "Choked Estuary",
          "qty": 1,
          "counts": "a land",
          "mv": 0,
          "type": "Land",
          "tags": [],
          "unsure": false
        },
        {
          "name": "Darkwater Catacombs",
          "qty": 1,
          "counts": "a land",
          "mv": 0,
          "type": "Land",
          "tags": [],
          "unsure": false
        },
        {
          "name": "Bojuka Bog",
          "qty": 1,
          "counts": "a land",
          "mv": 0,
          "type": "Land",
          "tags": [
            "Removal",
            "Answers graveyards"
          ],
          "unsure": false
        },
        {
          "name": "Underground River",
          "qty": 1,
          "counts": "a land",
          "mv": 0,
          "type": "Land",
          "tags": [],
          "unsure": false
        },
        {
          "name": "Temple of Deceit",
          "qty": 1,
          "counts": "a land",
          "mv": 0,
          "type": "Land",
          "tags": [],
          "unsure": false
        },
        {
          "name": "Reliquary Tower",
          "qty": 1,
          "counts": "a land",
          "mv": 0,
          "type": "Land",
          "tags": [],
          "unsure": false
        },
        {
          "name": "Tainted Isle",
          "qty": 1,
          "counts": "a land",
          "mv": 0,
          "type": "Land",
          "tags": [],
          "unsure": false
        },
        {
          "name": "Terramorphic Expanse",
          "qty": 1,
          "counts": "a land",
          "mv": 0,
          "type": "Land",
          "tags": [],
          "unsure": false
        },
        {
          "name": "Fetid Pools",
          "qty": 1,
          "counts": "a land",
          "mv": 0,
          "type": "Land",
          "tags": [],
          "unsure": false
        },
        {
          "name": "Dismal Backwater",
          "qty": 1,
          "counts": "a land",
          "mv": 0,
          "type": "Land",
          "tags": [],
          "unsure": false
        },
        {
          "name": "Jwar Isle Refuge",
          "qty": 1,
          "counts": "a land",
          "mv": 0,
          "type": "Land",
          "tags": [],
          "unsure": false
        },
        {
          "name": "Shipwreck Marsh",
          "qty": 1,
          "counts": "a land",
          "mv": 0,
          "type": "Land",
          "tags": [],
          "unsure": false
        },
        {
          "name": "Island",
          "qty": 10,
          "counts": "a land",
          "mv": 0,
          "type": "Land",
          "tags": [],
          "unsure": false
        },
        {
          "name": "Swamp",
          "qty": 8,
          "counts": "a land",
          "mv": 0,
          "type": "Land",
          "tags": [],
          "unsure": false
        }
      ]
    }
  ],
  "other": [
    {
      "key": "tutors",
      "text": "Tutors: you have 0, aim for 1 to 3.",
      "risk": "You'll find your key cards less often than the table expects.",
      "blocks": true
    },
    {
      "key": "share_0_2",
      "text": "Cards at two mana or less: you have 54%, aim for 43 to 49%.",
      "risk": "Cheap cards run out of steam in a long game.",
      "blocks": false
    },
    {
      "key": "commander_mv_cap",
      "text": "Cards at your commander's cost: you have 11, aim for up to 7.",
      "risk": "You'll cast one spell a turn while others cast two.",
      "blocks": false
    },
    {
      "key": "crowded",
      "text": "Crowded costs: two mana: 27, ideal 18.",
      "risk": "Too many cards compete for the same turn.",
      "blocks": false
    }
  ],
  "rules": [
    {
      "key": "tutors",
      "label": "Tutors",
      "value": "0",
      "number": 0.0,
      "aim": "1 to 3",
      "low": 1.0,
      "high": 3.0,
      "status": "low",
      "said": "too few",
      "odds": ""
    },
    {
      "key": "size",
      "label": "Cards in the deck",
      "value": "100",
      "number": 100.0,
      "aim": "100",
      "low": 100.0,
      "high": 100.0,
      "status": "ok",
      "said": "on target",
      "odds": ""
    },
    {
      "key": "singleton",
      "label": "Cards with too many copies",
      "value": "0",
      "number": 0.0,
      "aim": "none",
      "low": null,
      "high": null,
      "status": "ok",
      "said": "on target",
      "odds": ""
    },
    {
      "key": "color_identity",
      "label": "Cards outside your colors",
      "value": "0",
      "number": 0.0,
      "aim": "none",
      "low": null,
      "high": null,
      "status": "ok",
      "said": "on target",
      "odds": ""
    },
    {
      "key": "legality",
      "label": "Cards that aren't legal",
      "value": "0",
      "number": 0.0,
      "aim": "none",
      "low": null,
      "high": null,
      "status": "ok",
      "said": "on target",
      "odds": ""
    },
    {
      "key": "game_changers",
      "label": "Game Changers",
      "value": "0",
      "number": 0.0,
      "aim": "up to 3",
      "low": 0,
      "high": 3.0,
      "status": "ok",
      "said": "on target",
      "odds": ""
    },
    {
      "key": "fast_mana",
      "label": "Fast mana Game Changers",
      "value": "0",
      "number": 0.0,
      "aim": "none",
      "low": null,
      "high": null,
      "status": "ok",
      "said": "on target",
      "odds": ""
    },
    {
      "key": "two_card_combos",
      "label": "Two-card combos",
      "value": "0",
      "number": 0.0,
      "aim": "none",
      "low": null,
      "high": null,
      "status": "ok",
      "said": "on target",
      "odds": ""
    },
    {
      "key": "extra_turns",
      "label": "Extra-turn cards",
      "value": "0",
      "number": 0.0,
      "aim": "up to 1",
      "low": 0,
      "high": 1.0,
      "status": "ok",
      "said": "on target",
      "odds": ""
    },
    {
      "key": "land_denial",
      "label": "Cards that deny everyone's lands",
      "value": "0",
      "number": 0.0,
      "aim": "none",
      "low": null,
      "high": null,
      "status": "ok",
      "said": "on target",
      "odds": ""
    }
  ]
}
