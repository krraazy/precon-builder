// The sample audit the Deck Audit screens show until a deck is audited, and in the hosted preview, which can't reach
// the app: a real answer from POST /api/audit/start for the sample Anowon deck at Bracket 3, exported on 2026-12-21.
// The tags on the cards here are the Core Engine's own: they belong to the audit, never to the builder.
import type { AuditPayload } from "@/api/audit"

// The app sends more fields than the screens name (AuditPayload lists the ones they read), hence the cast.
export const sampleAudit = {
 "commanders": [
  "Anowon, the Ruin Thief"
 ],
 "verdict": {
  "state": "no",
  "headline": "Not signed off yet. 16 things need a fix or your okay.",
  "could_change": [
   "Aetherize"
  ]
 },
 "findings": [
  {
   "kind": "low",
   "group": "fix",
   "key": "ramp",
   "text": "Ramp: you have 7, aim for 10 to 12.",
   "risk": "You'll cast your commander late, after the table is set up.",
   "can_keep": true,
   "can_fix": true,
   "reason": "",
   "ask": [],
   "line": "",
   "suggestions": []
  },
  {
   "kind": "low",
   "group": "fix",
   "key": "ramp_early",
   "text": "Fast ramp: you have 6, aim for 8 or more.",
   "risk": "You'll cast your commander late, after the table is set up.",
   "can_keep": true,
   "can_fix": true,
   "reason": "",
   "ask": [],
   "line": "",
   "suggestions": []
  },
  {
   "kind": "low",
   "group": "fix",
   "key": "ramp_scaling",
   "text": "Scaling ramp: you have 1, aim for 2 to 4.",
   "risk": "You'll cast your commander late, after the table is set up.",
   "can_keep": true,
   "can_fix": true,
   "reason": "",
   "ask": [],
   "line": "",
   "suggestions": []
  },
  {
   "kind": "low",
   "group": "fix",
   "key": "card_advantage",
   "text": "Card advantage: you have 10, aim for 12 or more.",
   "risk": "When the first hand runs out, or a wipe hits, you'll have nothing left to play.",
   "can_keep": true,
   "can_fix": true,
   "reason": "",
   "ask": [],
   "line": "",
   "suggestions": []
  },
  {
   "kind": "low",
   "group": "fix",
   "key": "ca_rebuild",
   "text": "Card advantage that rebuilds after a wipe: you have 0, aim for 2 to 3.",
   "risk": "When the first hand runs out, or a wipe hits, you'll have nothing left to play.",
   "can_keep": true,
   "can_fix": true,
   "reason": "",
   "ask": [],
   "line": "",
   "suggestions": []
  },
  {
   "kind": "low",
   "group": "fix",
   "key": "ca_cheap",
   "text": "Card advantage at three mana or less: you have 5, aim for 7 to 9.",
   "risk": "Your card draw will compete with everything else you want to cast.",
   "can_keep": true,
   "can_fix": true,
   "reason": "",
   "ask": [],
   "line": "",
   "suggestions": []
  },
  {
   "kind": "low",
   "group": "fix",
   "key": "targeted",
   "text": "Removal: you have 9, aim for 10 to 12.",
   "risk": "Someone lands a game-winning card and nobody at your seat can answer it.",
   "can_keep": true,
   "can_fix": true,
   "reason": "",
   "ask": [],
   "line": "",
   "suggestions": []
  },
  {
   "kind": "low",
   "group": "fix",
   "key": "targeted_instant",
   "text": "Removal at instant speed: you have 56%, aim for 60% or more.",
   "risk": "You can only answer threats on your own turn.",
   "can_keep": true,
   "can_fix": true,
   "reason": "",
   "ask": [],
   "line": "",
   "suggestions": []
  },
  {
   "kind": "low",
   "group": "fix",
   "key": "targeted_artench",
   "text": "Answers to artifacts and enchantments: you have 3, aim for 4 or more.",
   "risk": "An artifact or enchantment engine can run away with the game.",
   "can_keep": true,
   "can_fix": true,
   "reason": "",
   "ask": [],
   "line": "",
   "suggestions": []
  },
  {
   "kind": "low",
   "group": "fix",
   "key": "targeted_land",
   "text": "Answers to lands: you have 0, aim for 1 or more.",
   "risk": "You can't stop a land that's winning the game.",
   "can_keep": true,
   "can_fix": true,
   "reason": "",
   "ask": [],
   "line": "",
   "suggestions": []
  },
  {
   "kind": "low",
   "group": "fix",
   "key": "mass",
   "text": "Table-wide effects: you have 5, aim for 6.",
   "risk": "One player fills the board and you can't start the game over.",
   "can_keep": true,
   "can_fix": true,
   "reason": "",
   "ask": [],
   "line": "",
   "suggestions": []
  },
  {
   "kind": "low",
   "group": "fix",
   "key": "protection",
   "text": "Protection and recursion: you have 5, aim for 10 to 12.",
   "risk": "The deck does its job less often, and losing one key card hurts more.",
   "can_keep": true,
   "can_fix": true,
   "reason": "",
   "ask": [],
   "line": "",
   "suggestions": []
  },
  {
   "kind": "low",
   "group": "fix",
   "key": "finishers",
   "text": "Cards that win the game: you have 1, aim for 3 to 4.",
   "risk": "You can build a great board and still not win.",
   "can_keep": true,
   "can_fix": true,
   "reason": "",
   "ask": [],
   "line": "",
   "suggestions": []
  },
  {
   "kind": "low",
   "group": "fix",
   "key": "closers",
   "text": "Ways to close the game: you have 3, aim for 7 to 8.",
   "risk": "You can build a great board and still not win.",
   "can_keep": true,
   "can_fix": true,
   "reason": "",
   "ask": [],
   "line": "",
   "suggestions": []
  },
  {
   "kind": "low",
   "group": "fix",
   "key": "closers_team",
   "text": "Ways to close that help your whole team: you have 2, aim for 4 or more.",
   "risk": "One good blocker can hold off your whole board.",
   "can_keep": true,
   "can_fix": true,
   "reason": "",
   "ask": [],
   "line": "",
   "suggestions": []
  },
  {
   "kind": "low",
   "group": "fix",
   "key": "tutors",
   "text": "Tutors: you have 0, aim for 1 to 3.",
   "risk": "You'll find your key cards less often than the table expects.",
   "can_keep": true,
   "can_fix": true,
   "reason": "",
   "ask": [],
   "line": "",
   "suggestions": []
  },
  {
   "kind": "watch",
   "group": "look",
   "key": "taplands",
   "text": "Lands that enter tapped: you have 7, aim for up to 4.",
   "risk": "You'll often play a turn behind.",
   "can_keep": true,
   "can_fix": true,
   "reason": "",
   "ask": [],
   "line": "",
   "suggestions": []
  },
  {
   "kind": "watch",
   "group": "look",
   "key": "mana_sinks",
   "text": "Uses for extra mana: you have 6, aim for 3 to 4.",
   "risk": "These cards push out the lands, ramp, and answers that let the plan happen.",
   "can_keep": true,
   "can_fix": true,
   "reason": "",
   "ask": [],
   "line": "",
   "suggestions": []
  },
  {
   "kind": "watch",
   "group": "look",
   "key": "share_0_2",
   "text": "Cards at two mana or less: you have 54%, aim for 43 to 49%.",
   "risk": "Cheap cards run out of steam in a long game.",
   "can_keep": true,
   "can_fix": true,
   "reason": "",
   "ask": [],
   "line": "",
   "suggestions": []
  },
  {
   "kind": "watch",
   "group": "look",
   "key": "commander_mv_cap",
   "text": "Cards at your commander's cost: you have 11, aim for up to 7.",
   "risk": "You'll cast one spell a turn while others cast two.",
   "can_keep": true,
   "can_fix": true,
   "reason": "",
   "ask": [],
   "line": "",
   "suggestions": []
  },
  {
   "kind": "watch",
   "group": "look",
   "key": "crowded",
   "text": "Crowded costs: two mana: 27, ideal 18.",
   "risk": "Too many cards compete for the same turn.",
   "can_keep": true,
   "can_fix": true,
   "reason": "",
   "ask": [],
   "line": "",
   "suggestions": []
  }
 ],
 "curve": {
  "commander_mv": 4,
  "notes": [
   {
    "key": "avg_mv",
    "label": "Average mana value",
    "value": "2.85",
    "aim": "2.8 to 3.2",
    "status": "ON",
    "said": "on target",
    "gap": 0,
    "why": [
     "The deck wins with an engine or a theme"
    ],
    "by_mv": [],
    "mv_target": "",
    "zones": [],
    "odds": "",
    "note": "",
    "ask": [],
    "cards": []
   },
   {
    "key": "share_0_2",
    "label": "Cards at two mana or less",
    "value": "54%",
    "aim": "43 to 49%",
    "status": "HIGH",
    "said": "too many",
    "gap": 5,
    "why": [
     "The deck wins with an engine or a theme"
    ],
    "by_mv": [],
    "mv_target": "",
    "zones": [],
    "odds": "",
    "note": "",
    "ask": [],
    "cards": [
     {
      "name": "Sol Ring",
      "why": "two mana or less"
     },
     {
      "name": "Arcane Signet",
      "why": "two mana or less"
     },
     {
      "name": "Talisman of Dominance",
      "why": "two mana or less"
     },
     {
      "name": "Frogtosser Banneret",
      "why": "two mana or less"
     },
     {
      "name": "Dimir Signet",
      "why": "two mana or less"
     },
     {
      "name": "Mind Stone",
      "why": "two mana or less"
     },
     {
      "name": "Fellwar Stone",
      "why": "two mana or less"
     },
     {
      "name": "Emrakul's Messenger",
      "why": "two mana or less"
     },
     {
      "name": "Drown in the Loch",
      "why": "two mana or less"
     },
     {
      "name": "Feed the Swarm",
      "why": "two mana or less"
     },
     {
      "name": "Counterspell",
      "why": "two mana or less"
     },
     {
      "name": "Merfolk Windrobber",
      "why": "two mana or less"
     },
     {
      "name": "Sygg, River Cutthroat",
      "why": "two mana or less"
     },
     {
      "name": "Ghostly Pilferer",
      "why": "two mana or less"
     },
     {
      "name": "Military Intelligence",
      "why": "two mana or less"
     },
     {
      "name": "Looter il-Kor",
      "why": "two mana or less"
     },
     {
      "name": "Shoreline Looter",
      "why": "two mana or less"
     },
     {
      "name": "Faerie Mastermind",
      "why": "two mana or less"
     },
     {
      "name": "Swiftfoot Boots",
      "why": "two mana or less"
     },
     {
      "name": "Soaring Thought-Thief",
      "why": "two mana or less"
     },
     {
      "name": "Slither Blade",
      "why": "two mana or less"
     },
     {
      "name": "Oona's Blackguard",
      "why": "two mana or less"
     },
     {
      "name": "Expedition Skulker",
      "why": "two mana or less"
     },
     {
      "name": "Triton Shorestalker",
      "why": "two mana or less"
     },
     {
      "name": "Thieves' Guild Enforcer",
      "why": "two mana or less"
     },
     {
      "name": "Invisible Stalker",
      "why": "two mana or less"
     },
     {
      "name": "Changeling Outcast",
      "why": "two mana or less"
     },
     {
      "name": "Faerie Vandal",
      "why": "two mana or less"
     },
     {
      "name": "Mercurial Spelldancer",
      "why": "two mana or less"
     },
     {
      "name": "Thieving Skydiver",
      "why": "two mana or less"
     },
     {
      "name": "Blackblade Reforged",
      "why": "two mana or less"
     },
     {
      "name": "Cloak and Dagger",
      "why": "two mana or less"
     },
     {
      "name": "Butch DeLoria, Tunnel Snake",
      "why": "two mana or less"
     }
    ]
   },
   {
    "key": "mv_3_4",
    "label": "Cards at three and four mana",
    "value": "22",
    "aim": "up to 30",
    "status": "ON",
    "said": "on target",
    "gap": 0,
    "why": [
     "The deck wins with an engine or a theme"
    ],
    "by_mv": [],
    "mv_target": "",
    "zones": [],
    "odds": "",
    "note": "",
    "ask": [],
    "cards": [
     {
      "name": "Commander's Sphere",
      "why": "3 mana"
     },
     {
      "name": "Prosperous Thief",
      "why": "3 mana"
     },
     {
      "name": "The Water Crystal",
      "why": "4 mana"
     },
     {
      "name": "Mari, the Killing Quill",
      "why": "3 mana"
     },
     {
      "name": "Grim Hireling",
      "why": "4 mana"
     },
     {
      "name": "Rankle, Master of Pranks",
      "why": "4 mana"
     },
     {
      "name": "Soul Manipulation",
      "why": "3 mana"
     },
     {
      "name": "Price of Fame",
      "why": "4 mana"
     },
     {
      "name": "Brazen Borrower // Petty Theft",
      "why": "3 mana"
     },
     {
      "name": "Aetherize",
      "why": "4 mana"
     },
     {
      "name": "Sure-Footed Infiltrator",
      "why": "4 mana"
     },
     {
      "name": "Reconnaissance Mission",
      "why": "4 mana"
     },
     {
      "name": "Distant Melody",
      "why": "4 mana"
     },
     {
      "name": "Bident of Thassa",
      "why": "4 mana"
     },
     {
      "name": "Morbid Opportunist",
      "why": "3 mana"
     },
     {
      "name": "Nighthawk Scavenger",
      "why": "3 mana"
     },
     {
      "name": "Deathcult Rogue",
      "why": "3 mana"
     },
     {
      "name": "Marsh Flitter",
      "why": "4 mana"
     },
     {
      "name": "Whispersteel Dagger",
      "why": "3 mana"
     },
     {
      "name": "Bonehoard",
      "why": "4 mana"
     },
     {
      "name": "Shadow Stinger",
      "why": "3 mana"
     },
     {
      "name": "Varragoth, Bloodsky Sire",
      "why": "3 mana"
     }
    ]
   },
   {
    "key": "cap_4",
    "label": "Four-mana cards",
    "value": "11",
    "aim": "no target",
    "status": "ON",
    "said": "",
    "gap": 0,
    "why": [
     "The deck wins with an engine or a theme",
     "The limit at your commander's cost applies instead"
    ],
    "by_mv": [],
    "mv_target": "",
    "zones": [],
    "odds": "",
    "note": "",
    "ask": [],
    "cards": [
     {
      "name": "The Water Crystal",
      "why": "4 mana"
     },
     {
      "name": "Grim Hireling",
      "why": "4 mana"
     },
     {
      "name": "Rankle, Master of Pranks",
      "why": "4 mana"
     },
     {
      "name": "Price of Fame",
      "why": "4 mana"
     },
     {
      "name": "Aetherize",
      "why": "4 mana"
     },
     {
      "name": "Sure-Footed Infiltrator",
      "why": "4 mana"
     },
     {
      "name": "Reconnaissance Mission",
      "why": "4 mana"
     },
     {
      "name": "Distant Melody",
      "why": "4 mana"
     },
     {
      "name": "Bident of Thassa",
      "why": "4 mana"
     },
     {
      "name": "Marsh Flitter",
      "why": "4 mana"
     },
     {
      "name": "Bonehoard",
      "why": "4 mana"
     }
    ]
   },
   {
    "key": "cap_5",
    "label": "Five-mana cards",
    "value": "3",
    "aim": "up to 7",
    "status": "ON",
    "said": "on target",
    "gap": 0,
    "why": [
     "The deck wins with an engine or a theme"
    ],
    "by_mv": [],
    "mv_target": "",
    "zones": [],
    "odds": "",
    "note": "",
    "ask": [],
    "cards": [
     {
      "name": "Zareth San, the Trickster",
      "why": "5 mana"
     },
     {
      "name": "Earwig Squad",
      "why": "5 mana"
     },
     {
      "name": "Scytheclaw",
      "why": "5 mana"
     }
    ]
   },
   {
    "key": "cap_6",
    "label": "Cards at six mana and up",
    "value": "3",
    "aim": "up to 5",
    "status": "ON",
    "said": "on target",
    "gap": 0,
    "why": [
     "The deck wins with an engine or a theme"
    ],
    "by_mv": [],
    "mv_target": "",
    "zones": [],
    "odds": "",
    "note": "",
    "ask": [],
    "cards": [
     {
      "name": "Enigma Thief",
      "why": "7 mana"
     },
     {
      "name": "In Garruk's Wake",
      "why": "9 mana"
     },
     {
      "name": "Singularity Rupture",
      "why": "6 mana"
     }
    ]
   },
   {
    "key": "commander_mv_cap",
    "label": "Cards at your commander's cost",
    "value": "11",
    "aim": "up to 7",
    "status": "HIGH",
    "said": "too many",
    "gap": 4,
    "why": [],
    "by_mv": [],
    "mv_target": "",
    "zones": [],
    "odds": "",
    "note": "",
    "ask": [],
    "cards": [
     {
      "name": "The Water Crystal",
      "why": "4 mana"
     },
     {
      "name": "Grim Hireling",
      "why": "4 mana"
     },
     {
      "name": "Rankle, Master of Pranks",
      "why": "4 mana"
     },
     {
      "name": "Price of Fame",
      "why": "4 mana"
     },
     {
      "name": "Aetherize",
      "why": "4 mana"
     },
     {
      "name": "Sure-Footed Infiltrator",
      "why": "4 mana"
     },
     {
      "name": "Reconnaissance Mission",
      "why": "4 mana"
     },
     {
      "name": "Distant Melody",
      "why": "4 mana"
     },
     {
      "name": "Bident of Thassa",
      "why": "4 mana"
     },
     {
      "name": "Marsh Flitter",
      "why": "4 mana"
     },
     {
      "name": "Bonehoard",
      "why": "4 mana"
     }
    ]
   },
   {
    "key": "two_mv_peak",
    "label": "Two mana is your tallest bar",
    "value": "yes",
    "aim": "yes",
    "status": "ON",
    "said": "on target",
    "gap": 0,
    "why": [],
    "by_mv": [],
    "mv_target": "",
    "zones": [],
    "odds": "",
    "note": "Two mana: 27 cards. Three mana: 11.",
    "ask": [],
    "cards": []
   },
   {
    "key": "crowded",
    "label": "Crowded costs",
    "value": "1",
    "aim": "none",
    "status": "HIGH",
    "said": "too many",
    "gap": 1,
    "why": [],
    "by_mv": [],
    "mv_target": "",
    "zones": [],
    "odds": "",
    "note": "two mana: 27, ideal 18",
    "ask": [],
    "cards": [
     {
      "name": "Arcane Signet",
      "why": "2 mana"
     },
     {
      "name": "Talisman of Dominance",
      "why": "2 mana"
     },
     {
      "name": "Frogtosser Banneret",
      "why": "2 mana"
     },
     {
      "name": "Dimir Signet",
      "why": "2 mana"
     },
     {
      "name": "Mind Stone",
      "why": "2 mana"
     },
     {
      "name": "Fellwar Stone",
      "why": "2 mana"
     },
     {
      "name": "Emrakul's Messenger",
      "why": "2 mana"
     },
     {
      "name": "Drown in the Loch",
      "why": "2 mana"
     },
     {
      "name": "Feed the Swarm",
      "why": "2 mana"
     },
     {
      "name": "Counterspell",
      "why": "2 mana"
     },
     {
      "name": "Sygg, River Cutthroat",
      "why": "2 mana"
     },
     {
      "name": "Ghostly Pilferer",
      "why": "2 mana"
     },
     {
      "name": "Military Intelligence",
      "why": "2 mana"
     },
     {
      "name": "Looter il-Kor",
      "why": "2 mana"
     },
     {
      "name": "Shoreline Looter",
      "why": "2 mana"
     },
     {
      "name": "Faerie Mastermind",
      "why": "2 mana"
     },
     {
      "name": "Swiftfoot Boots",
      "why": "2 mana"
     },
     {
      "name": "Soaring Thought-Thief",
      "why": "2 mana"
     },
     {
      "name": "Oona's Blackguard",
      "why": "2 mana"
     },
     {
      "name": "Expedition Skulker",
      "why": "2 mana"
     },
     {
      "name": "Invisible Stalker",
      "why": "2 mana"
     },
     {
      "name": "Faerie Vandal",
      "why": "2 mana"
     },
     {
      "name": "Mercurial Spelldancer",
      "why": "2 mana"
     },
     {
      "name": "Thieving Skydiver",
      "why": "2 mana"
     },
     {
      "name": "Blackblade Reforged",
      "why": "2 mana"
     },
     {
      "name": "Cloak and Dagger",
      "why": "2 mana"
     },
     {
      "name": "Butch DeLoria, Tunnel Snake",
      "why": "2 mana"
     }
    ]
   },
   {
    "key": "proactive",
    "label": "Early plays for turns one and two",
    "value": "29",
    "aim": "12 or more",
    "status": "ON",
    "said": "on target",
    "gap": 0,
    "why": [
     "The deck wins with an engine or a theme"
    ],
    "by_mv": [],
    "mv_target": "",
    "zones": [],
    "odds": "96.2% to hold one by turn 2",
    "note": "",
    "ask": [],
    "cards": [
     {
      "name": "Sol Ring",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Arcane Signet",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Talisman of Dominance",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Frogtosser Banneret",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Dimir Signet",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Mind Stone",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Fellwar Stone",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Emrakul's Messenger",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Merfolk Windrobber",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Sygg, River Cutthroat",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Ghostly Pilferer",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Military Intelligence",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Looter il-Kor",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Shoreline Looter",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Faerie Mastermind",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Swiftfoot Boots",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Soaring Thought-Thief",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Slither Blade",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Oona's Blackguard",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Expedition Skulker",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Triton Shorestalker",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Thieves' Guild Enforcer",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Invisible Stalker",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Changeling Outcast",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Faerie Vandal",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Mercurial Spelldancer",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Blackblade Reforged",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Cloak and Dagger",
      "why": "something to do on turn one or two"
     },
     {
      "name": "Butch DeLoria, Tunnel Snake",
      "why": "something to do on turn one or two"
     }
    ]
   }
  ],
  "odds": {
   "lands": 38,
   "library": 99,
   "hand": [
    {
     "lands": 0,
     "pct": 2.9
    },
    {
     "lands": 1,
     "pct": 14.2
    },
    {
     "lands": 2,
     "pct": 28.1
    },
    {
     "lands": 3,
     "pct": 29.6
    },
    {
     "lands": 4,
     "pct": 17.8
    },
    {
     "lands": 5,
     "pct": 6.2
    },
    {
     "lands": 6,
     "pct": 1.1
    },
    {
     "lands": 7,
     "pct": 0.1
    }
   ],
   "keepable": 75.5,
   "average": 2.69,
   "drops": [
    {
     "turn": 2,
     "pct": 92.5
    },
    {
     "turn": 3,
     "pct": 81.9
    },
    {
     "turn": 4,
     "pct": 67.6
    },
    {
     "turn": 5,
     "pct": 51.9
    },
    {
     "turn": 6,
     "pct": 37.2
    }
   ]
  },
  "piles": [
   {
    "mv": 1,
    "crowded": false,
    "label": "1",
    "have": 6,
    "ideal": 9,
    "cards": [
     "Changeling Outcast",
     "Merfolk Windrobber",
     "Slither Blade",
     "Sol Ring",
     "Thieves' Guild Enforcer",
     "Triton Shorestalker"
    ]
   },
   {
    "mv": 2,
    "crowded": true,
    "label": "2",
    "have": 27,
    "ideal": 18,
    "cards": [
     "Arcane Signet",
     "Blackblade Reforged",
     "Butch DeLoria, Tunnel Snake",
     "Cloak and Dagger",
     "Counterspell",
     "Dimir Signet",
     "Drown in the Loch",
     "Emrakul's Messenger",
     "Expedition Skulker",
     "Faerie Mastermind",
     "Faerie Vandal",
     "Feed the Swarm",
     "Fellwar Stone",
     "Frogtosser Banneret",
     "Ghostly Pilferer",
     "Invisible Stalker",
     "Looter il-Kor",
     "Mercurial Spelldancer",
     "Military Intelligence",
     "Mind Stone",
     "Oona's Blackguard",
     "Shoreline Looter",
     "Soaring Thought-Thief",
     "Swiftfoot Boots",
     "Sygg, River Cutthroat",
     "Talisman of Dominance",
     "Thieving Skydiver"
    ]
   },
   {
    "mv": 3,
    "crowded": false,
    "label": "3",
    "have": 11,
    "ideal": 15,
    "cards": [
     "Brazen Borrower // Petty Theft",
     "Commander's Sphere",
     "Deathcult Rogue",
     "Mari, the Killing Quill",
     "Morbid Opportunist",
     "Nighthawk Scavenger",
     "Prosperous Thief",
     "Shadow Stinger",
     "Soul Manipulation",
     "Varragoth, Bloodsky Sire",
     "Whispersteel Dagger"
    ]
   },
   {
    "mv": 4,
    "crowded": true,
    "label": "4",
    "have": 11,
    "ideal": 7,
    "cards": [
     "Aetherize",
     "Bident of Thassa",
     "Bonehoard",
     "Distant Melody",
     "Grim Hireling",
     "Marsh Flitter",
     "Price of Fame",
     "Rankle, Master of Pranks",
     "Reconnaissance Mission",
     "Sure-Footed Infiltrator",
     "The Water Crystal"
    ]
   },
   {
    "mv": 5,
    "crowded": false,
    "label": "5",
    "have": 3,
    "ideal": 5,
    "cards": [
     "Earwig Squad",
     "Scytheclaw",
     "Zareth San, the Trickster"
    ]
   },
   {
    "mv": 6,
    "crowded": false,
    "label": "6+",
    "have": 3,
    "ideal": 5,
    "cards": [
     "Enigma Thief",
     "In Garruk's Wake",
     "Singularity Rupture"
    ]
   }
  ]
 },
 "turns": [
  {
   "turn": "Turn 2",
   "do": "Play a two-mana ramp card."
  },
  {
   "turn": "Turn 3",
   "do": "Cast your commander a turn early."
  }
 ],
 "archetype": null,
 "categories": [
  {
   "key": "ramp",
   "title": "Ramp",
   "about": "Gets your commander and your big turns out early.",
   "main": {
    "key": "ramp",
    "label": "Ramp",
    "value": "7",
    "aim": "10 to 12",
    "status": "LOW",
    "said": "too few",
    "gap": 3,
    "why": [
     "The deck wins with an engine or a theme"
    ],
    "by_mv": [
     1,
     5,
     1,
     0,
     0,
     0
    ],
    "mv_target": "8 or more at one or two mana, 2 to 4 at three or more.",
    "zones": [
     {
      "key": "ramp_early",
      "from": 1,
      "to": 2,
      "span": "1 to 2 mana",
      "have": "6",
      "aim": "8 or more",
      "status": "LOW",
      "said": "too few",
      "label": "Fast ramp"
     },
     {
      "key": "ramp_scaling",
      "from": 3,
      "to": 6,
      "span": "3 mana or more",
      "have": "1",
      "aim": "2 to 4",
      "status": "LOW",
      "said": "too few",
      "label": "Scaling ramp"
     }
    ],
    "odds": "",
    "note": "",
    "ask": [],
    "cards": [
     {
      "name": "Sol Ring",
      "why": "makes mana at 1 mana"
     },
     {
      "name": "Arcane Signet",
      "why": "makes mana at 2 mana"
     },
     {
      "name": "Talisman of Dominance",
      "why": "makes mana at 2 mana"
     },
     {
      "name": "Dimir Signet",
      "why": "makes mana at 2 mana"
     },
     {
      "name": "Mind Stone",
      "why": "makes mana at 2 mana"
     },
     {
      "name": "Commander's Sphere",
      "why": "makes mana at 3 mana"
     },
     {
      "name": "Fellwar Stone",
      "why": "makes mana at 2 mana"
     }
    ]
   },
   "subs": [
    {
     "key": "ramp_early",
     "label": "Fast ramp",
     "value": "6",
     "aim": "8 or more",
     "status": "LOW",
     "said": "too few",
     "gap": 2,
     "why": [
      "The deck wins with an engine or a theme",
      "Never below 8"
     ],
     "by_mv": [
      1,
      5,
      0,
      0,
      0,
      0
     ],
     "mv_target": "All at one or two mana.",
     "zones": [],
     "odds": "44.4% to hold one by turn 2",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Sol Ring",
       "why": "makes mana at 1 mana"
      },
      {
       "name": "Arcane Signet",
       "why": "makes mana at 2 mana"
      },
      {
       "name": "Talisman of Dominance",
       "why": "makes mana at 2 mana"
      },
      {
       "name": "Dimir Signet",
       "why": "makes mana at 2 mana"
      },
      {
       "name": "Mind Stone",
       "why": "makes mana at 2 mana"
      },
      {
       "name": "Fellwar Stone",
       "why": "makes mana at 2 mana"
      }
     ]
    },
    {
     "key": "ramp_scaling",
     "label": "Scaling ramp",
     "value": "1",
     "aim": "2 to 4",
     "status": "LOW",
     "said": "too few",
     "gap": 1,
     "why": [
      "The deck wins with an engine or a theme"
     ],
     "by_mv": [
      0,
      0,
      1,
      0,
      0,
      0
     ],
     "mv_target": "All at three mana or more.",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Commander's Sphere",
       "why": "makes mana at 3 mana"
      }
     ]
    },
    {
     "key": "two_mana_rocks",
     "label": "Two-mana rocks",
     "value": "5",
     "aim": "no target",
     "status": "ON",
     "said": "",
     "gap": 0,
     "why": [],
     "by_mv": [
      0,
      5,
      0,
      0,
      0,
      0
     ],
     "mv_target": "No mana value target in the primer.",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Arcane Signet",
       "why": "makes mana at 2 mana"
      },
      {
       "name": "Talisman of Dominance",
       "why": "makes mana at 2 mana"
      },
      {
       "name": "Dimir Signet",
       "why": "makes mana at 2 mana"
      },
      {
       "name": "Mind Stone",
       "why": "makes mana at 2 mana"
      },
      {
       "name": "Fellwar Stone",
       "why": "makes mana at 2 mana"
      }
     ]
    },
    {
     "key": "ramp_explosive",
     "label": "Burst ramp",
     "value": "4",
     "aim": "3 to 4",
     "status": "ON",
     "said": "on target",
     "gap": 0,
     "why": [
      "The deck wins with an engine or a theme",
      "Bracket 3"
     ],
     "by_mv": [
      0,
      1,
      2,
      1,
      0,
      0
     ],
     "mv_target": "No mana value target in the primer.",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Prosperous Thief",
       "why": "it keeps making Treasures"
      },
      {
       "name": "Mari, the Killing Quill",
       "why": "a burst of Treasures"
      },
      {
       "name": "Emrakul's Messenger",
       "why": "it keeps making Treasures"
      },
      {
       "name": "Grim Hireling",
       "why": "it keeps making Treasures"
      }
     ]
    }
   ],
   "also": []
  },
  {
   "key": "cards",
   "title": "Card advantage",
   "about": "Keeps your hand full after the first few turns.",
   "main": {
    "key": "card_advantage",
    "label": "Card advantage",
    "value": "10",
    "aim": "12 or more",
    "status": "LOW",
    "said": "too few",
    "gap": 2,
    "why": [
     "The deck wins with an engine or a theme"
    ],
    "by_mv": [
     0,
     4,
     1,
     5,
     0,
     0
    ],
    "mv_target": "About 8 at three mana or less, about 4 at four or more.",
    "zones": [
     {
      "key": "ca_cheap",
      "from": 1,
      "to": 3,
      "span": "1 to 3 mana",
      "have": "5",
      "aim": "7 to 9",
      "status": "LOW",
      "said": "too few",
      "label": "Card advantage at three mana or less"
     },
     {
      "key": "ca_big",
      "from": 4,
      "to": 6,
      "span": "4 mana or more",
      "have": "5",
      "aim": "3 to 5",
      "status": "ON",
      "said": "on target",
      "label": "Card advantage at four mana and up"
     }
    ],
    "odds": "",
    "note": "",
    "ask": [],
    "cards": [
     {
      "name": "Rankle, Master of Pranks",
      "why": "draws cards again and again on its own"
     },
     {
      "name": "Sygg, River Cutthroat",
      "why": "draws cards again and again on its own"
     },
     {
      "name": "Ghostly Pilferer",
      "why": "draws cards again and again on its own"
     },
     {
      "name": "Sure-Footed Infiltrator",
      "why": "draws cards again and again from what your deck does"
     },
     {
      "name": "Military Intelligence",
      "why": "draws cards again and again from what your deck does"
     },
     {
      "name": "Reconnaissance Mission",
      "why": "draws cards again and again from what your deck does"
     },
     {
      "name": "Distant Melody",
      "why": "nets 2 cards from what your deck does"
     },
     {
      "name": "Bident of Thassa",
      "why": "draws cards again and again from what your deck does"
     },
     {
      "name": "Morbid Opportunist",
      "why": "draws cards again and again from what your deck does"
     },
     {
      "name": "Faerie Mastermind",
      "why": "draws cards again and again on its own"
     }
    ]
   },
   "subs": [
    {
     "key": "ca_engine",
     "label": "Card advantage from your engine",
     "value": "6",
     "aim": "5 to 6",
     "status": "ON",
     "said": "on target",
     "gap": 0,
     "why": [
      "The deck wins with an engine or a theme"
     ],
     "by_mv": [
      0,
      1,
      1,
      4,
      0,
      0
     ],
     "mv_target": "No mana value target in the primer.",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Sure-Footed Infiltrator",
       "why": "draws cards again and again from what your deck does"
      },
      {
       "name": "Military Intelligence",
       "why": "draws cards again and again from what your deck does"
      },
      {
       "name": "Reconnaissance Mission",
       "why": "draws cards again and again from what your deck does"
      },
      {
       "name": "Distant Melody",
       "why": "nets 2 cards from what your deck does"
      },
      {
       "name": "Bident of Thassa",
       "why": "draws cards again and again from what your deck does"
      },
      {
       "name": "Morbid Opportunist",
       "why": "draws cards again and again from what your deck does"
      }
     ]
    },
    {
     "key": "ca_independent",
     "label": "Card advantage that works on its own",
     "value": "4",
     "aim": "3 to 4",
     "status": "ON",
     "said": "on target",
     "gap": 0,
     "why": [
      "The deck wins with an engine or a theme"
     ],
     "by_mv": [
      0,
      3,
      0,
      1,
      0,
      0
     ],
     "mv_target": "No mana value target in the primer.",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Rankle, Master of Pranks",
       "why": "draws cards again and again on its own"
      },
      {
       "name": "Sygg, River Cutthroat",
       "why": "draws cards again and again on its own"
      },
      {
       "name": "Ghostly Pilferer",
       "why": "draws cards again and again on its own"
      },
      {
       "name": "Faerie Mastermind",
       "why": "draws cards again and again on its own"
      }
     ]
    },
    {
     "key": "ca_rebuild",
     "label": "Card advantage that rebuilds after a wipe",
     "value": "0",
     "aim": "2 to 3",
     "status": "LOW",
     "said": "too few",
     "gap": 2,
     "why": [
      "The deck wins with an engine or a theme"
     ],
     "by_mv": [
      0,
      0,
      0,
      0,
      0,
      0
     ],
     "mv_target": "No mana value target in the primer.",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": []
    }
   ],
   "also": [
    {
     "key": "ca_cheap",
     "label": "Card advantage at three mana or less",
     "value": "5",
     "aim": "7 to 9",
     "status": "LOW",
     "said": "too few",
     "gap": 2,
     "why": [
      "The deck wins with an engine or a theme"
     ],
     "by_mv": [
      0,
      4,
      1,
      0,
      0,
      0
     ],
     "mv_target": "No mana value target in the primer.",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Sygg, River Cutthroat",
       "why": "draws cards again and again on its own"
      },
      {
       "name": "Ghostly Pilferer",
       "why": "draws cards again and again on its own"
      },
      {
       "name": "Military Intelligence",
       "why": "draws cards again and again from what your deck does"
      },
      {
       "name": "Morbid Opportunist",
       "why": "draws cards again and again from what your deck does"
      },
      {
       "name": "Faerie Mastermind",
       "why": "draws cards again and again on its own"
      }
     ]
    },
    {
     "key": "ca_big",
     "label": "Card advantage at four mana and up",
     "value": "5",
     "aim": "3 to 5",
     "status": "ON",
     "said": "on target",
     "gap": 0,
     "why": [
      "The deck wins with an engine or a theme"
     ],
     "by_mv": [
      0,
      0,
      0,
      5,
      0,
      0
     ],
     "mv_target": "No mana value target in the primer.",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Rankle, Master of Pranks",
       "why": "draws cards again and again on its own"
      },
      {
       "name": "Sure-Footed Infiltrator",
       "why": "draws cards again and again from what your deck does"
      },
      {
       "name": "Reconnaissance Mission",
       "why": "draws cards again and again from what your deck does"
      },
      {
       "name": "Distant Melody",
       "why": "nets 2 cards from what your deck does"
      },
      {
       "name": "Bident of Thassa",
       "why": "draws cards again and again from what your deck does"
      }
     ]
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
    "aim": "10 to 12",
    "status": "LOW",
    "said": "too few",
    "gap": 1,
    "why": [
     "The deck wins with an engine or a theme"
    ],
    "by_mv": [
     0,
     4,
     2,
     2,
     0,
     0
    ],
    "mv_target": "50% or more at one or two mana, and up to 4 catch-alls at three or four.",
    "zones": [
     {
      "key": "targeted_cheap",
      "from": 1,
      "to": 2,
      "span": "1 to 2 mana",
      "have": "56%",
      "aim": "50% or more",
      "status": "ON",
      "said": "on target",
      "label": "Removal at one or two mana"
     }
    ],
    "odds": "70.4% to hold one by turn 5",
    "note": "",
    "ask": [],
    "cards": [
     {
      "name": "Drown in the Loch",
      "why": "answers one of their cards"
     },
     {
      "name": "Grim Hireling",
      "why": "answers one of their cards"
     },
     {
      "name": "Soul Manipulation",
      "why": "removal is one of its modes"
     },
     {
      "name": "Feed the Swarm",
      "why": "answers one of their cards"
     },
     {
      "name": "Counterspell",
      "why": "answers one of their cards"
     },
     {
      "name": "Price of Fame",
      "why": "answers one of their cards"
     },
     {
      "name": "Brazen Borrower // Petty Theft",
      "why": "answers one of their cards"
     },
     {
      "name": "Thieving Skydiver",
      "why": "takes one of their cards"
     },
     {
      "name": "Bojuka Bog",
      "why": "answers one of their cards"
     }
    ]
   },
   "subs": [
    {
     "key": "targeted_instant",
     "label": "Removal at instant speed",
     "value": "56%",
     "aim": "60% or more",
     "status": "LOW",
     "said": "too few",
     "gap": 4,
     "why": [
      "The deck wins with an engine or a theme",
      "Bracket 3"
     ],
     "by_mv": [
      0,
      2,
      2,
      1,
      0,
      0
     ],
     "mv_target": "No mana value target in the primer.",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Drown in the Loch",
       "why": "instant speed"
      },
      {
       "name": "Soul Manipulation",
       "why": "instant speed"
      },
      {
       "name": "Counterspell",
       "why": "instant speed"
      },
      {
       "name": "Price of Fame",
       "why": "instant speed"
      },
      {
       "name": "Brazen Borrower // Petty Theft",
       "why": "instant speed"
      }
     ]
    },
    {
     "key": "targeted_artench",
     "label": "Answers to artifacts and enchantments",
     "value": "3",
     "aim": "4 or more",
     "status": "LOW",
     "said": "too few",
     "gap": 1,
     "why": [
      "The deck wins with an engine or a theme",
      "Never below 4"
     ],
     "by_mv": [
      0,
      2,
      1,
      0,
      0,
      0
     ],
     "mv_target": "No mana value target in the primer.",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Feed the Swarm",
       "why": "answers artifacts or enchantments"
      },
      {
       "name": "Brazen Borrower // Petty Theft",
       "why": "answers artifacts or enchantments"
      },
      {
       "name": "Thieving Skydiver",
       "why": "answers artifacts or enchantments"
      }
     ]
    },
    {
     "key": "targeted_land",
     "label": "Answers to lands",
     "value": "0",
     "aim": "1 or more",
     "status": "LOW",
     "said": "too few",
     "gap": 1,
     "why": [
      "Never below 1"
     ],
     "by_mv": [
      0,
      0,
      0,
      0,
      0,
      0
     ],
     "mv_target": "No mana value target in the primer.",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": []
    },
    {
     "key": "targeted_graveyard",
     "label": "Answers to graveyards",
     "value": "1",
     "aim": "1 or more",
     "status": "ON",
     "said": "on target",
     "gap": 0,
     "why": [
      "Never below 1"
     ],
     "by_mv": [
      0,
      0,
      0,
      0,
      0,
      0
     ],
     "mv_target": "No mana value target in the primer.",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Bojuka Bog",
       "why": "answers a graveyard"
      }
     ]
    },
    {
     "key": "targeted_catchall",
     "label": "Catch-alls at three or four mana",
     "value": "1",
     "aim": "up to 4",
     "status": "ON",
     "said": "on target",
     "gap": 0,
     "why": [
      "The deck wins with an engine or a theme"
     ],
     "by_mv": [
      0,
      0,
      1,
      0,
      0,
      0
     ],
     "mv_target": "No mana value target in the primer.",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Brazen Borrower // Petty Theft",
       "why": "answers almost any kind of permanent"
      }
     ]
    }
   ],
   "also": [
    {
     "key": "targeted_cheap",
     "label": "Removal at one or two mana",
     "value": "56%",
     "aim": "50% or more",
     "status": "ON",
     "said": "on target",
     "gap": 0,
     "why": [
      "The deck wins with an engine or a theme"
     ],
     "by_mv": [
      0,
      4,
      0,
      0,
      0,
      0
     ],
     "mv_target": "No mana value target in the primer.",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Drown in the Loch",
       "why": "two mana or less"
      },
      {
       "name": "Feed the Swarm",
       "why": "two mana or less"
      },
      {
       "name": "Counterspell",
       "why": "two mana or less"
      },
      {
       "name": "Thieving Skydiver",
       "why": "two mana or less"
      },
      {
       "name": "Bojuka Bog",
       "why": "two mana or less"
      }
     ]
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
    "aim": "6",
    "status": "LOW",
    "said": "too few",
    "gap": 1,
    "why": [
     "The deck wins with an engine or a theme"
    ],
    "by_mv": [
     0,
     0,
     0,
     2,
     0,
     3
    ],
    "mv_target": "1 or more full reset at four mana or less.",
    "zones": [],
    "odds": "",
    "note": "",
    "ask": [],
    "cards": [
     {
      "name": "Enigma Thief",
      "why": "answers a card from each opponent"
     },
     {
      "name": "Rankle, Master of Pranks",
      "why": "makes every opponent sacrifice"
     },
     {
      "name": "Aetherize",
      "why": "clears the table's boards"
     },
     {
      "name": "In Garruk's Wake",
      "why": "clears the table's boards"
     },
     {
      "name": "Singularity Rupture",
      "why": "clears the table's boards"
     }
    ]
   },
   "subs": [
    {
     "key": "resets",
     "label": "Full resets",
     "value": "3",
     "aim": "2 to 4",
     "status": "ON",
     "said": "on target",
     "gap": 0,
     "why": [
      "The deck wins with an engine or a theme",
      "Never below 2"
     ],
     "by_mv": [
      0,
      0,
      0,
      1,
      0,
      2
     ],
     "mv_target": "1 or more full reset at four mana or less.",
     "zones": [
      {
       "key": "resets_cheap",
       "from": 1,
       "to": 4,
       "span": "1 to 4 mana",
       "have": "1",
       "aim": "1 or more",
       "status": "ON",
       "said": "on target",
       "label": "Full resets at four mana or less"
      }
     ],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Aetherize",
       "why": "clears creatures off opponents' boards"
      },
      {
       "name": "In Garruk's Wake",
       "why": "clears creatures off opponents' boards"
      },
      {
       "name": "Singularity Rupture",
       "why": "clears creatures off opponents' boards"
      }
     ]
    },
    {
     "key": "creature_wipes",
     "label": "Creature wipes",
     "value": "2",
     "aim": "up to 3",
     "status": "ON",
     "said": "on target",
     "gap": 0,
     "why": [],
     "by_mv": [
      0,
      0,
      0,
      0,
      0,
      2
     ],
     "mv_target": "No mana value target in the primer.",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "In Garruk's Wake",
       "why": "kills creatures across the table"
      },
      {
       "name": "Singularity Rupture",
       "why": "kills creatures across the table"
      }
     ]
    }
   ],
   "also": [
    {
     "key": "resets_cheap",
     "label": "Full resets at four mana or less",
     "value": "1",
     "aim": "1 or more",
     "status": "ON",
     "said": "on target",
     "gap": 0,
     "why": [
      "The deck wins with an engine or a theme"
     ],
     "by_mv": [
      0,
      0,
      0,
      1,
      0,
      0
     ],
     "mv_target": "No mana value target in the primer.",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [
      "Aetherize"
     ],
     "cards": [
      {
       "name": "Aetherize",
       "why": "clears creatures off opponents' boards"
      }
     ]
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
    "aim": "30 or more",
    "status": "ON",
    "said": "on target",
    "gap": 0,
    "why": [
     "The deck wins with an engine or a theme",
     "Never below 24"
    ],
    "by_mv": [
     5,
     17,
     8,
     5,
     3,
     1
    ],
    "mv_target": "No mana value target in the primer.",
    "zones": [],
    "odds": "",
    "note": "",
    "ask": [],
    "cards": [
     {
      "name": "Anowon, the Ruin Thief",
      "why": "your commander"
     },
     {
      "name": "Frogtosser Banneret",
      "why": "a card for your theme, not upkeep"
     },
     {
      "name": "Zareth San, the Trickster",
      "why": "an ability you can pay for again and again"
     },
     {
      "name": "Prosperous Thief",
      "why": "it keeps making Treasures"
     },
     {
      "name": "The Water Crystal",
      "why": "an ability you can pay for again and again"
     },
     {
      "name": "Mari, the Killing Quill",
      "why": "a burst of Treasures"
     },
     {
      "name": "Emrakul's Messenger",
      "why": "it keeps making Treasures"
     },
     {
      "name": "Drown in the Loch",
      "why": "counters what would hurt you"
     },
     {
      "name": "Grim Hireling",
      "why": "it keeps making Treasures"
     },
     {
      "name": "Rankle, Master of Pranks",
      "why": "hurts opponents without attacking"
     },
     {
      "name": "Soul Manipulation",
      "why": "counters what would hurt you"
     },
     {
      "name": "Counterspell",
      "why": "counters what would hurt you"
     },
     {
      "name": "In Garruk's Wake",
      "why": "clears the way for your team"
     },
     {
      "name": "Merfolk Windrobber",
      "why": "a card for your theme, not upkeep"
     },
     {
      "name": "Looter il-Kor",
      "why": "a card for your theme, not upkeep"
     },
     {
      "name": "Shoreline Looter",
      "why": "a card for your theme, not upkeep"
     },
     {
      "name": "Faerie Mastermind",
      "why": "an ability you can pay for again and again"
     },
     {
      "name": "Swiftfoot Boots",
      "why": "shields your side"
     },
     {
      "name": "Soaring Thought-Thief",
      "why": "a card for your theme, not upkeep"
     },
     {
      "name": "Slither Blade",
      "why": "a card for your theme, not upkeep"
     },
     {
      "name": "Oona's Blackguard",
      "why": "a card for your theme, not upkeep"
     },
     {
      "name": "Expedition Skulker",
      "why": "a card for your theme, not upkeep"
     },
     {
      "name": "Triton Shorestalker",
      "why": "a card for your theme, not upkeep"
     },
     {
      "name": "Thieves' Guild Enforcer",
      "why": "a card for your theme, not upkeep"
     },
     {
      "name": "Invisible Stalker",
      "why": "a card for your theme, not upkeep"
     },
     {
      "name": "Nighthawk Scavenger",
      "why": "a card for your theme, not upkeep"
     },
     {
      "name": "Changeling Outcast",
      "why": "a card for your theme, not upkeep"
     },
     {
      "name": "Deathcult Rogue",
      "why": "a card for your theme, not upkeep"
     },
     {
      "name": "Earwig Squad",
      "why": "a card for your theme, not upkeep"
     },
     {
      "name": "Faerie Vandal",
      "why": "a card for your theme, not upkeep"
     },
     {
      "name": "Marsh Flitter",
      "why": "a card for your theme, not upkeep"
     },
     {
      "name": "Mercurial Spelldancer",
      "why": "a card for your theme, not upkeep"
     },
     {
      "name": "Blackblade Reforged",
      "why": "a card for your theme, not upkeep"
     },
     {
      "name": "Whispersteel Dagger",
      "why": "a card for your theme, not upkeep"
     },
     {
      "name": "Cloak and Dagger",
      "why": "shields your side"
     },
     {
      "name": "Butch DeLoria, Tunnel Snake",
      "why": "an ability you can pay for again and again"
     },
     {
      "name": "Scytheclaw",
      "why": "hurts opponents without attacking"
     },
     {
      "name": "Bonehoard",
      "why": "a card for your theme, not upkeep"
     },
     {
      "name": "Shadow Stinger",
      "why": "a card for your theme, not upkeep"
     },
     {
      "name": "Varragoth, Bloodsky Sire",
      "why": "an ability you can pay for again and again"
     },
     {
      "name": "Rogue's Passage",
      "why": "an ability you can pay for again and again"
     }
    ]
   },
   "subs": [
    {
     "key": "protection",
     "label": "Protection and recursion",
     "value": "5",
     "aim": "10 to 12",
     "status": "LOW",
     "said": "too few",
     "gap": 5,
     "why": [
      "The deck needs your commander in play",
      "The deck wins with an engine or a theme",
      "Bracket 3",
      "Never below 2"
     ],
     "by_mv": [
      0,
      4,
      1,
      0,
      0,
      0
     ],
     "mv_target": "70% or more at three mana or less.",
     "zones": [
      {
       "key": "protection_cheap",
       "from": 1,
       "to": 3,
       "span": "1 to 3 mana",
       "have": "100%",
       "aim": "70% or more",
       "status": "ON",
       "said": "on target",
       "label": "Protection at three mana or less"
      }
     ],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Drown in the Loch",
       "why": "counters what would hurt you"
      },
      {
       "name": "Soul Manipulation",
       "why": "counters what would hurt you"
      },
      {
       "name": "Counterspell",
       "why": "counters what would hurt you"
      },
      {
       "name": "Swiftfoot Boots",
       "why": "shields your side"
      },
      {
       "name": "Cloak and Dagger",
       "why": "shields your side"
      }
     ]
    },
    {
     "key": "recursion",
     "label": "Recursion",
     "value": "1",
     "aim": "no target",
     "status": "ON",
     "said": "",
     "gap": 0,
     "why": [],
     "by_mv": [
      0,
      0,
      1,
      0,
      0,
      0
     ],
     "mv_target": "No mana value target in the primer.",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Soul Manipulation",
       "why": "brings cards back from your graveyard"
      }
     ]
    },
    {
     "key": "mana_sinks",
     "label": "Uses for extra mana",
     "value": "6",
     "aim": "3 to 4",
     "status": "HIGH",
     "said": "too many",
     "gap": 2,
     "why": [],
     "by_mv": [
      0,
      2,
      1,
      1,
      1,
      0
     ],
     "mv_target": "No mana value target in the primer.",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Zareth San, the Trickster",
       "why": "an ability you can pay for again and again"
      },
      {
       "name": "The Water Crystal",
       "why": "an ability you can pay for again and again"
      },
      {
       "name": "Faerie Mastermind",
       "why": "an ability you can pay for again and again"
      },
      {
       "name": "Butch DeLoria, Tunnel Snake",
       "why": "an ability you can pay for again and again"
      },
      {
       "name": "Varragoth, Bloodsky Sire",
       "why": "an ability you can pay for again and again"
      },
      {
       "name": "Rogue's Passage",
       "why": "an ability you can pay for again and again"
      }
     ]
    },
    {
     "key": "finishers",
     "label": "Cards that win the game",
     "value": "1",
     "aim": "3 to 4",
     "status": "LOW",
     "said": "too few",
     "gap": 2,
     "why": [
      "Never below 2"
     ],
     "by_mv": [
      0,
      0,
      0,
      0,
      1,
      0
     ],
     "mv_target": "No mana value target in the primer.",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Scytheclaw",
       "why": "hurts opponents without attacking"
      }
     ]
    },
    {
     "key": "closers",
     "label": "Ways to close the game",
     "value": "3",
     "aim": "7 to 8",
     "status": "LOW",
     "said": "too few",
     "gap": 4,
     "why": [
      "The deck wins with an engine or a theme"
     ],
     "by_mv": [
      0,
      0,
      0,
      1,
      1,
      1
     ],
     "mv_target": "No mana value target in the primer.",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Rankle, Master of Pranks",
       "why": "hurts opponents without attacking"
      },
      {
       "name": "In Garruk's Wake",
       "why": "clears the way for your team"
      },
      {
       "name": "Scytheclaw",
       "why": "hurts opponents without attacking"
      }
     ]
    },
    {
     "key": "closers_team",
     "label": "Ways to close that help your whole team",
     "value": "2",
     "aim": "4 or more",
     "status": "LOW",
     "said": "too few",
     "gap": 2,
     "why": [
      "The deck wins with an engine or a theme"
     ],
     "by_mv": [
      0,
      0,
      0,
      1,
      0,
      1
     ],
     "mv_target": "No mana value target in the primer.",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Rankle, Master of Pranks",
       "why": "hurts opponents without attacking"
      },
      {
       "name": "In Garruk's Wake",
       "why": "clears the way for your team"
      }
     ]
    },
    {
     "key": "two_job",
     "label": "Cards that do two jobs",
     "value": "10",
     "aim": "7 or more",
     "status": "ON",
     "said": "on target",
     "gap": 0,
     "why": [],
     "by_mv": [],
     "mv_target": "",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Drown in the Loch",
       "why": "removal and plan"
      },
      {
       "name": "Grim Hireling",
       "why": "removal and plan"
      },
      {
       "name": "Rankle, Master of Pranks",
       "why": "card advantage and table-wide effect and plan"
      },
      {
       "name": "Soul Manipulation",
       "why": "removal and plan"
      },
      {
       "name": "Counterspell",
       "why": "removal and plan"
      },
      {
       "name": "In Garruk's Wake",
       "why": "table-wide effect and plan"
      },
      {
       "name": "Faerie Mastermind",
       "why": "card advantage and plan"
      },
      {
       "name": "Rogue's Passage",
       "why": "land and plan"
      },
      {
       "name": "Bojuka Bog",
       "why": "land and removal"
      }
     ]
    }
   ],
   "also": [
    {
     "key": "protection_cheap",
     "label": "Protection at three mana or less",
     "value": "100%",
     "aim": "70% or more",
     "status": "ON",
     "said": "on target",
     "gap": 0,
     "why": [],
     "by_mv": [
      0,
      4,
      1,
      0,
      0,
      0
     ],
     "mv_target": "No mana value target in the primer.",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Drown in the Loch",
       "why": "three mana or less"
      },
      {
       "name": "Soul Manipulation",
       "why": "three mana or less"
      },
      {
       "name": "Counterspell",
       "why": "three mana or less"
      },
      {
       "name": "Swiftfoot Boots",
       "why": "three mana or less"
      },
      {
       "name": "Cloak and Dagger",
       "why": "three mana or less"
      }
     ]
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
    "aim": "37 to 40",
    "status": "ON",
    "said": "on target",
    "gap": 0,
    "why": [
     "The deck wins with an engine or a theme",
     "Never below 36.5"
    ],
    "by_mv": [],
    "mv_target": "",
    "zones": [],
    "odds": "",
    "note": "",
    "ask": [],
    "cards": [
     {
      "name": "Command Tower",
      "why": "a land"
     },
     {
      "name": "Sunken Hollow",
      "why": "a land"
     },
     {
      "name": "Path of Ancestry",
      "why": "a land"
     },
     {
      "name": "Exotic Orchard",
      "why": "a land"
     },
     {
      "name": "Evolving Wilds",
      "why": "a land"
     },
     {
      "name": "Rogue's Passage",
      "why": "a land"
     },
     {
      "name": "Drowned Catacomb",
      "why": "a land"
     },
     {
      "name": "Dimir Aqueduct",
      "why": "a land"
     },
     {
      "name": "Choked Estuary",
      "why": "a land"
     },
     {
      "name": "Darkwater Catacombs",
      "why": "a land"
     },
     {
      "name": "Bojuka Bog",
      "why": "a land"
     },
     {
      "name": "Underground River",
      "why": "a land"
     },
     {
      "name": "Temple of Deceit",
      "why": "a land"
     },
     {
      "name": "Reliquary Tower",
      "why": "a land"
     },
     {
      "name": "Tainted Isle",
      "why": "a land"
     },
     {
      "name": "Terramorphic Expanse",
      "why": "a land"
     },
     {
      "name": "Fetid Pools",
      "why": "a land"
     },
     {
      "name": "Dismal Backwater",
      "why": "a land"
     },
     {
      "name": "Jwar Isle Refuge",
      "why": "a land"
     },
     {
      "name": "Shipwreck Marsh",
      "why": "a land"
     },
     {
      "name": "10 Island",
      "why": "a land"
     },
     {
      "name": "8 Swamp",
      "why": "a land"
     }
    ]
   },
   "subs": [
    {
     "key": "taplands",
     "label": "Lands that enter tapped",
     "value": "7",
     "aim": "up to 4",
     "status": "HIGH",
     "said": "too many",
     "gap": 3,
     "why": [],
     "by_mv": [],
     "mv_target": "",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Path of Ancestry",
       "why": "always enters tapped"
      },
      {
       "name": "Dimir Aqueduct",
       "why": "always enters tapped"
      },
      {
       "name": "Bojuka Bog",
       "why": "always enters tapped"
      },
      {
       "name": "Temple of Deceit",
       "why": "always enters tapped"
      },
      {
       "name": "Fetid Pools",
       "why": "always enters tapped"
      },
      {
       "name": "Dismal Backwater",
       "why": "always enters tapped"
      },
      {
       "name": "Jwar Isle Refuge",
       "why": "always enters tapped"
      }
     ]
    },
    {
     "key": "colorless_lands",
     "label": "Lands that make no color",
     "value": "2",
     "aim": "up to 4",
     "status": "ON",
     "said": "on target",
     "gap": 0,
     "why": [],
     "by_mv": [],
     "mv_target": "",
     "zones": [],
     "odds": "",
     "note": "",
     "ask": [],
     "cards": [
      {
       "name": "Rogue's Passage",
       "why": "makes no colored mana"
      },
      {
       "name": "Reliquary Tower",
       "why": "makes no colored mana"
      }
     ]
    },
    {
     "key": "color_sources",
     "label": "Colors for your commander",
     "value": "31",
     "aim": "16 or more",
     "status": "ON",
     "said": "on target",
     "gap": 0,
     "why": [],
     "by_mv": [],
     "mv_target": "",
     "zones": [],
     "odds": "",
     "note": "For your commander: black 31 of 16, blue 32 of 16.",
     "ask": [],
     "cards": [
      {
       "name": "Command Tower",
       "why": "makes blue, black"
      },
      {
       "name": "Arcane Signet",
       "why": "makes blue, black"
      },
      {
       "name": "Sunken Hollow",
       "why": "makes blue, black"
      },
      {
       "name": "Path of Ancestry",
       "why": "makes blue, black"
      },
      {
       "name": "Exotic Orchard",
       "why": "makes blue, black"
      },
      {
       "name": "Talisman of Dominance",
       "why": "makes blue, black"
      },
      {
       "name": "Evolving Wilds",
       "why": "makes blue, black"
      },
      {
       "name": "Dimir Signet",
       "why": "makes blue, black"
      },
      {
       "name": "Commander's Sphere",
       "why": "makes blue, black"
      },
      {
       "name": "Fellwar Stone",
       "why": "makes blue, black"
      },
      {
       "name": "Drowned Catacomb",
       "why": "makes blue, black"
      },
      {
       "name": "Dimir Aqueduct",
       "why": "makes blue, black"
      },
      {
       "name": "Choked Estuary",
       "why": "makes blue, black"
      },
      {
       "name": "Darkwater Catacombs",
       "why": "makes blue, black"
      },
      {
       "name": "Bojuka Bog",
       "why": "makes black"
      },
      {
       "name": "Underground River",
       "why": "makes blue, black"
      },
      {
       "name": "Temple of Deceit",
       "why": "makes blue, black"
      },
      {
       "name": "Tainted Isle",
       "why": "makes blue, black"
      },
      {
       "name": "Terramorphic Expanse",
       "why": "makes blue, black"
      },
      {
       "name": "Fetid Pools",
       "why": "makes blue, black"
      },
      {
       "name": "Dismal Backwater",
       "why": "makes blue, black"
      },
      {
       "name": "Jwar Isle Refuge",
       "why": "makes blue, black"
      },
      {
       "name": "Shipwreck Marsh",
       "why": "makes blue, black"
      },
      {
       "name": "Island",
       "why": "makes blue"
      },
      {
       "name": "Swamp",
       "why": "makes black"
      }
     ]
    },
    {
     "key": "real_lands_for_mdfcs",
     "label": "Lands when you run spell-lands",
     "value": "38",
     "aim": "no target",
     "status": "ON",
     "said": "",
     "gap": 0,
     "why": [],
     "by_mv": [],
     "mv_target": "",
     "zones": [],
     "odds": "",
     "note": "You run 0 spell-lands.",
     "ask": [],
     "cards": []
    }
   ],
   "also": []
  }
 ],
 "brackets": {
  "game_changers": [
   {
    "aim": "none",
    "over": false,
    "short": false
   },
   {
    "aim": "none",
    "over": false,
    "short": false
   },
   {
    "aim": "up to 3",
    "over": false,
    "short": false
   },
   {
    "aim": "up to 6",
    "over": false,
    "short": false
   }
  ],
  "fast_mana": [
   {
    "aim": "none",
    "over": false,
    "short": false
   },
   {
    "aim": "none",
    "over": false,
    "short": false
   },
   {
    "aim": "none",
    "over": false,
    "short": false
   },
   {
    "aim": "up to 3",
    "over": false,
    "short": false
   }
  ],
  "two_card_combos": [
   {
    "aim": "none",
    "over": false,
    "short": false
   },
   {
    "aim": "none",
    "over": false,
    "short": false
   },
   {
    "aim": "none",
    "over": false,
    "short": false
   },
   {
    "aim": "no target",
    "over": false,
    "short": false
   }
  ],
  "extra_turns": [
   {
    "aim": "up to 1",
    "over": false,
    "short": false
   },
   {
    "aim": "up to 1",
    "over": false,
    "short": false
   },
   {
    "aim": "up to 1",
    "over": false,
    "short": false
   },
   {
    "aim": "no target",
    "over": false,
    "short": false
   }
  ],
  "land_denial": [
   {
    "aim": "none",
    "over": false,
    "short": false
   },
   {
    "aim": "none",
    "over": false,
    "short": false
   },
   {
    "aim": "none",
    "over": false,
    "short": false
   },
   {
    "aim": "none",
    "over": false,
    "short": false
   }
  ],
  "tutors": [
   {
    "aim": "0 to 1",
    "over": false,
    "short": false
   },
   {
    "aim": "0 to 2",
    "over": false,
    "short": false
   },
   {
    "aim": "1 to 3",
    "over": false,
    "short": true
   },
   {
    "aim": "3 to 6",
    "over": false,
    "short": true
   }
  ],
  "ramp_explosive": [
   {
    "aim": "0 to 1",
    "over": true,
    "short": false
   },
   {
    "aim": "1 to 3",
    "over": true,
    "short": false
   },
   {
    "aim": "3 to 4",
    "over": false,
    "short": false
   },
   {
    "aim": "4 to 6",
    "over": false,
    "short": false
   }
  ]
 },
 "tests": [
  {
   "result": null,
   "note": "",
   "key": "stress_1",
   "title": "Opponents go wide and you don't draw a wipe",
   "question": "Can you race with evasion, stall, or reset only their side?",
   "numbers": [
    "closers_team",
    "mass",
    "resets"
   ]
  },
  {
   "result": null,
   "note": "",
   "key": "stress_2",
   "title": "Your protection is countered and a wipe resolves",
   "question": "Can you rebuild in one or two turns, from recursion or from draw that needs no board?",
   "numbers": [
    "ca_rebuild",
    "recursion",
    "ca_independent"
   ]
  },
  {
   "result": null,
   "note": "",
   "key": "stress_3",
   "title": "Your commander dies two or three times",
   "question": "Each recast costs two more. Does the rest of the deck still work and win?",
   "numbers": [
    "ramp",
    "ca_independent",
    "finishers"
   ]
  },
  {
   "result": null,
   "note": "",
   "key": "stress_4",
   "title": "Your card draw never shows up",
   "question": "On turns 10 to 15, do the cards you draw off the top still do something?",
   "numbers": [
    "mana_sinks",
    "real_lands_for_mdfcs"
   ]
  },
  {
   "result": null,
   "note": "",
   "key": "stress_5",
   "title": "Your best engine card is exiled",
   "question": "Recursion can't fetch it. Do about seven cards do the same job?",
   "numbers": [
    "ca_engine",
    "closers"
   ]
  },
  {
   "result": null,
   "note": "",
   "key": "goldfish_t7",
   "title": "How fast the deck wins with nobody stopping it",
   "question": "Play to the end of turn 7 with realistic combat. Could you win now, or with the right draw next turn?",
   "numbers": [
    "proactive",
    "ramp_early",
    "closers"
   ]
  }
 ],
 "rules": [
  {
   "key": "tutors",
   "label": "Tutors",
   "value": "0",
   "aim": "1 to 3",
   "status": "LOW",
   "said": "too few",
   "gap": 1,
   "why": [
    "Bracket 3"
   ],
   "by_mv": [],
   "mv_target": "",
   "zones": [],
   "odds": "",
   "note": "",
   "ask": [],
   "cards": []
  },
  {
   "key": "size",
   "label": "Cards in the deck",
   "value": "100",
   "aim": "100",
   "status": "ON",
   "said": "on target",
   "gap": 0,
   "why": [],
   "by_mv": [],
   "mv_target": "",
   "zones": [],
   "odds": "",
   "note": "",
   "ask": [],
   "cards": []
  },
  {
   "key": "singleton",
   "label": "Cards with too many copies",
   "value": "0",
   "aim": "none",
   "status": "ON",
   "said": "on target",
   "gap": 0,
   "why": [],
   "by_mv": [],
   "mv_target": "",
   "zones": [],
   "odds": "",
   "note": "",
   "ask": [],
   "cards": []
  },
  {
   "key": "color_identity",
   "label": "Cards outside your colors",
   "value": "0",
   "aim": "none",
   "status": "ON",
   "said": "on target",
   "gap": 0,
   "why": [],
   "by_mv": [],
   "mv_target": "",
   "zones": [],
   "odds": "",
   "note": "",
   "ask": [],
   "cards": []
  },
  {
   "key": "legality",
   "label": "Cards that aren't legal",
   "value": "0",
   "aim": "none",
   "status": "ON",
   "said": "on target",
   "gap": 0,
   "why": [],
   "by_mv": [],
   "mv_target": "",
   "zones": [],
   "odds": "",
   "note": "",
   "ask": [],
   "cards": []
  },
  {
   "key": "game_changers",
   "label": "Game Changers",
   "value": "0",
   "aim": "up to 3",
   "status": "ON",
   "said": "on target",
   "gap": 0,
   "why": [],
   "by_mv": [],
   "mv_target": "",
   "zones": [],
   "odds": "",
   "note": "",
   "ask": [],
   "cards": []
  },
  {
   "key": "fast_mana",
   "label": "Fast mana Game Changers",
   "value": "0",
   "aim": "none",
   "status": "ON",
   "said": "on target",
   "gap": 0,
   "why": [],
   "by_mv": [],
   "mv_target": "",
   "zones": [],
   "odds": "",
   "note": "",
   "ask": [],
   "cards": []
  },
  {
   "key": "two_card_combos",
   "label": "Two-card combos",
   "value": "0",
   "aim": "none",
   "status": "ON",
   "said": "on target",
   "gap": 0,
   "why": [],
   "by_mv": [],
   "mv_target": "",
   "zones": [],
   "odds": "",
   "note": "",
   "ask": [],
   "cards": []
  },
  {
   "key": "extra_turns",
   "label": "Extra-turn cards",
   "value": "0",
   "aim": "up to 1",
   "status": "ON",
   "said": "on target",
   "gap": 0,
   "why": [],
   "by_mv": [],
   "mv_target": "",
   "zones": [],
   "odds": "",
   "note": "",
   "ask": [],
   "cards": []
  },
  {
   "key": "land_denial",
   "label": "Cards that deny everyone's lands",
   "value": "0",
   "aim": "none",
   "status": "ON",
   "said": "on target",
   "gap": 0,
   "why": [],
   "by_mv": [],
   "mv_target": "",
   "zones": [],
   "odds": "",
   "note": "",
   "ask": [],
   "cards": []
  }
 ],
 "unmeasured": [
  "How fast the deck wins with nobody stopping it",
  "Opponents go wide and you don't draw a wipe",
  "Your protection is countered and a wipe resolves",
  "Your commander dies two or three times",
  "Your card draw never shows up",
  "Your best engine card is exiled"
 ],
 "confirm": [
  {
   "name": "Aetherize",
   "decides": true,
   "jobs": [
    {
     "key": "reset",
     "label": "Full reset",
     "why": "clears creatures off opponents' boards",
     "sure": false,
     "ask": "a full reset"
    }
   ]
  },
  {
   "name": "Rankle, Master of Pranks",
   "decides": false,
   "jobs": [
    {
     "key": "mass",
     "label": "Table-wide effect",
     "why": "makes every opponent sacrifice",
     "sure": false,
     "ask": "a table-wide effect"
    }
   ]
  },
  {
   "name": "Soul Manipulation",
   "decides": false,
   "jobs": [
    {
     "key": "targeted",
     "label": "Removal",
     "why": "removal is one of its modes",
     "sure": false,
     "ask": "removal"
    }
   ]
  },
  {
   "name": "Scytheclaw",
   "decides": false,
   "jobs": [
    {
     "key": "finisher",
     "label": "Wins the game",
     "why": "hurts opponents without attacking",
     "sure": false,
     "ask": "a card that wins the game"
    }
   ]
  }
 ],
 "cards": {
  "Anowon, the Ruin Thief": {
   "name": "Anowon, the Ruin Thief",
   "qty": 1,
   "mv": 4.0,
   "cost": "{2}{U}{B}",
   "image": "https://cards.scryfall.io/normal/front/b/c/bca84fc4-4710-44c8-b90a-73ef888714d8.jpg?1783929494",
   "artist": null,
   "text": "Other Rogues you control get +1/+1.\nWhenever one or more Rogues you control deal combat damage to a player, that player mills a card for each 1 damage dealt to them. If the player mills at least one creature card this way, you draw a card. (To mill a card, a player puts the top card of their library into their graveyard.)",
   "type": "Creature",
   "type_line": "Legendary Creature — Vampire Rogue",
   "price": 0.49,
   "pt": "2/4",
   "written": "",
   "jobs": [
    {
     "key": "ca_engine",
     "label": "Card advantage from your engine",
     "why": "draws cards again and again from what your deck does",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Command Tower": {
   "name": "Command Tower",
   "qty": 1,
   "mv": 0,
   "cost": "",
   "image": "https://cards.scryfall.io/normal/front/1/a/1ac6cb62-45da-4e9a-84c6-09e6eacf0664.jpg?1789644465",
   "artist": null,
   "text": "{T}: Add one mana of any color in your commander's color identity.",
   "type": "Land",
   "type_line": "Land",
   "price": 0.25,
   "pt": null,
   "written": "",
   "jobs": [],
   "answers": {}
  },
  "Sol Ring": {
   "name": "Sol Ring",
   "qty": 1,
   "mv": 1.0,
   "cost": "{1}",
   "image": "https://cards.scryfall.io/normal/front/8/e/8ee443cc-e17a-493b-9c93-1f9e141a30e4.jpg?1789644446",
   "artist": null,
   "text": "{T}: Add {C}{C}.",
   "type": "Artifact",
   "type_line": "Artifact",
   "price": 1.42,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "ramp_early",
     "label": "Fast ramp",
     "why": "makes mana at 1 mana",
     "sure": true
    },
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Arcane Signet": {
   "name": "Arcane Signet",
   "qty": 1,
   "mv": 2.0,
   "cost": "{2}",
   "image": "https://cards.scryfall.io/normal/front/c/6/c6b6117c-faab-4bbb-b851-07bd8061ef03.jpg?1789644435",
   "artist": null,
   "text": "{T}: Add one mana of any color in your commander's color identity.",
   "type": "Artifact",
   "type_line": "Artifact",
   "price": 0.54,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "ramp_early",
     "label": "Fast ramp",
     "why": "makes mana at 2 mana",
     "sure": true
    },
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Sunken Hollow": {
   "name": "Sunken Hollow",
   "qty": 1,
   "mv": 0,
   "cost": "",
   "image": "https://cards.scryfall.io/normal/front/3/a/3a8eef9b-9b03-42cd-a27a-07021bf0b33f.jpg?1783903191",
   "artist": null,
   "text": "({T}: Add {U} or {B}.)\nThis land enters tapped unless you control two or more basic lands.",
   "type": "Land",
   "type_line": "Land — Island Swamp",
   "price": 0.33,
   "pt": null,
   "written": "",
   "jobs": [],
   "answers": {}
  },
  "Path of Ancestry": {
   "name": "Path of Ancestry",
   "qty": 1,
   "mv": 0,
   "cost": "",
   "image": "https://cards.scryfall.io/normal/front/b/1/b1aaa7b0-1cac-4a92-b880-7ef1ac00618f.jpg?1785759407",
   "artist": null,
   "text": "This land enters tapped.\n{T}: Add one mana of any color in your commander's color identity. When that mana is spent to cast a creature spell that shares a creature type with your commander, scry 1. (Look at the top card of your library. You may put that card on the bottom.)",
   "type": "Land",
   "type_line": "Land",
   "price": null,
   "pt": null,
   "written": "",
   "jobs": [],
   "answers": {}
  },
  "Exotic Orchard": {
   "name": "Exotic Orchard",
   "qty": 1,
   "mv": 0,
   "cost": "",
   "image": "https://cards.scryfall.io/normal/front/d/1/d11c5fe0-1528-4c94-a8cc-42bcab9d7487.jpg?1787743263",
   "artist": null,
   "text": "{T}: Add one mana of any color that a land an opponent controls could produce.",
   "type": "Land",
   "type_line": "Land",
   "price": null,
   "pt": null,
   "written": "",
   "jobs": [],
   "answers": {}
  },
  "Talisman of Dominance": {
   "name": "Talisman of Dominance",
   "qty": 1,
   "mv": 2.0,
   "cost": "{2}",
   "image": "https://cards.scryfall.io/normal/front/7/8/78d5366f-eb6d-4ec1-880b-111872863766.jpg?1789599840",
   "artist": null,
   "text": "{T}: Add {C}.\n{T}: Add {U} or {B}. This artifact deals 1 damage to you.",
   "type": "Artifact",
   "type_line": "Artifact",
   "price": 0.49,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "ramp_early",
     "label": "Fast ramp",
     "why": "makes mana at 2 mana",
     "sure": true
    },
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Evolving Wilds": {
   "name": "Evolving Wilds",
   "qty": 1,
   "mv": 0,
   "cost": "",
   "image": "https://cards.scryfall.io/normal/front/c/0/c0318a48-30e4-4ef7-be3d-5e561c5ce428.jpg?1783903203",
   "artist": null,
   "text": "{T}, Sacrifice this land: Search your library for a basic land card, put it onto the battlefield tapped, then shuffle.",
   "type": "Land",
   "type_line": "Land",
   "price": 0.33,
   "pt": null,
   "written": "",
   "jobs": [],
   "answers": {}
  },
  "Frogtosser Banneret": {
   "name": "Frogtosser Banneret",
   "qty": 1,
   "mv": 2.0,
   "cost": "{1}{B}",
   "image": "https://cards.scryfall.io/normal/front/b/e/bec81e20-b644-421a-9c93-5a3dc52eb88b.jpg?1783929477",
   "artist": null,
   "text": "Haste\nGoblin spells and Rogue spells you cast cost {1} less to cast.",
   "type": "Creature",
   "type_line": "Creature — Goblin Rogue",
   "price": 0.34,
   "pt": "1/1",
   "written": "",
   "jobs": [
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "a card for your theme, not upkeep",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Zareth San, the Trickster": {
   "name": "Zareth San, the Trickster",
   "qty": 1,
   "mv": 5.0,
   "cost": "{3}{U}{B}",
   "image": "https://cards.scryfall.io/normal/front/9/c/9cfe4fbe-277f-410c-9eee-f7617f4cb850.jpg?1783929318",
   "artist": null,
   "text": "Flash\n{2}{U}{B}, Return an unblocked attacking Rogue you control to its owner's hand: Put this card from your hand onto the battlefield tapped and attacking.\nWhenever Zareth San deals combat damage to a player, you may put target permanent card from that player's graveyard onto the battlefield under your control.",
   "type": "Creature",
   "type_line": "Legendary Creature — Merfolk Rogue",
   "price": 0.28,
   "pt": "4/4",
   "written": "",
   "jobs": [
    {
     "key": "mana_sink",
     "label": "Use for extra mana",
     "why": "an ability you can pay for again and again",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "an ability you can pay for again and again",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Dimir Signet": {
   "name": "Dimir Signet",
   "qty": 1,
   "mv": 2.0,
   "cost": "{2}",
   "image": "https://cards.scryfall.io/normal/front/0/8/0862060d-3198-4eeb-af8c-efeb27f42a99.jpg?1789599833",
   "artist": null,
   "text": "{1}, {T}: Add {U}{B}.",
   "type": "Artifact",
   "type_line": "Artifact",
   "price": 0.31,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "ramp_early",
     "label": "Fast ramp",
     "why": "makes mana at 2 mana",
     "sure": true
    },
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Mind Stone": {
   "name": "Mind Stone",
   "qty": 1,
   "mv": 2.0,
   "cost": "{2}",
   "image": "https://cards.scryfall.io/normal/front/b/3/b30a8f92-ce42-4b27-a893-bcf97fde228d.jpg?1785759375",
   "artist": null,
   "text": "{T}: Add {C}.\n{1}, {T}, Sacrifice this artifact: Draw a card.",
   "type": "Artifact",
   "type_line": "Artifact",
   "price": null,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "ramp_early",
     "label": "Fast ramp",
     "why": "makes mana at 2 mana",
     "sure": true
    },
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Commander's Sphere": {
   "name": "Commander's Sphere",
   "qty": 1,
   "mv": 3.0,
   "cost": "{3}",
   "image": "https://cards.scryfall.io/normal/front/a/0/a0d50603-e31f-4cd7-b4b6-49847d99eb2e.jpg?1783904531",
   "artist": null,
   "text": "{T}: Add one mana of any color in your commander's color identity.\nSacrifice this artifact: Draw a card.",
   "type": "Artifact",
   "type_line": "Artifact",
   "price": 0.3,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "ramp_scaling",
     "label": "Scaling ramp",
     "why": "makes mana at 3 mana",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Fellwar Stone": {
   "name": "Fellwar Stone",
   "qty": 1,
   "mv": 2.0,
   "cost": "{2}",
   "image": "https://cards.scryfall.io/normal/front/3/e/3ef87948-0ad9-4757-a692-2262c8e24367.jpg?1785759354",
   "artist": null,
   "text": "{T}: Add one mana of any color that a land an opponent controls could produce.",
   "type": "Artifact",
   "type_line": "Artifact",
   "price": null,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "ramp_early",
     "label": "Fast ramp",
     "why": "makes mana at 2 mana",
     "sure": true
    },
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Prosperous Thief": {
   "name": "Prosperous Thief",
   "qty": 1,
   "mv": 3.0,
   "cost": "{2}{U}",
   "image": "https://cards.scryfall.io/normal/front/d/a/da3f683e-5a28-4ae7-b53b-851b957123ba.jpg?1783923897",
   "artist": null,
   "text": "Ninjutsu {1}{U} ({1}{U}, Return an unblocked attacker you control to hand: Put this card onto the battlefield from your hand tapped and attacking.)\nWhenever one or more Ninja or Rogue creatures you control deal combat damage to a player, create a Treasure token. (It's an artifact with \"{T}, Sacrifice this token: Add one mana of any color.\")",
   "type": "Creature",
   "type_line": "Creature — Human Ninja",
   "price": 0.24,
   "pt": "3/2",
   "written": "",
   "jobs": [
    {
     "key": "ramp_explosive",
     "label": "Burst ramp",
     "why": "it keeps making Treasures",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "it keeps making Treasures",
     "sure": true
    }
   ],
   "answers": {}
  },
  "The Water Crystal": {
   "name": "The Water Crystal",
   "qty": 1,
   "mv": 4.0,
   "cost": "{2}{U}{U}",
   "image": "https://cards.scryfall.io/normal/front/e/0/e0af8436-797b-4e1f-b21a-d8e93701c3c9.jpg?1783906626",
   "artist": null,
   "text": "Blue spells you cast cost {1} less to cast.\nIf an opponent would mill one or more cards, they mill that many cards plus four instead.\n{4}{U}{U}, {T}: Each opponent mills cards equal to the number of cards in your hand.",
   "type": "Artifact",
   "type_line": "Legendary Artifact",
   "price": 4.06,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "mana_sink",
     "label": "Use for extra mana",
     "why": "an ability you can pay for again and again",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "an ability you can pay for again and again",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Mari, the Killing Quill": {
   "name": "Mari, the Killing Quill",
   "qty": 1,
   "mv": 3.0,
   "cost": "{1}{B}{B}",
   "image": "https://cards.scryfall.io/normal/front/6/b/6b4b3c1a-671c-422d-a98c-7d750760ca46.jpg?1783911928",
   "artist": null,
   "text": "Whenever a creature an opponent controls dies, exile it with a hit counter on it.\nAssassins, Mercenaries, and Rogues you control have deathtouch and \"Whenever this creature deals combat damage to a player, you may remove a hit counter from a card that player owns in exile. If you do, draw a card and create two Treasure tokens.\"",
   "type": "Creature",
   "type_line": "Legendary Creature — Vampire Assassin",
   "price": 5.81,
   "pt": "3/2",
   "written": "",
   "jobs": [
    {
     "key": "ramp_explosive",
     "label": "Burst ramp",
     "why": "a burst of Treasures",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "a burst of Treasures",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Emrakul's Messenger": {
   "name": "Emrakul's Messenger",
   "qty": 1,
   "mv": 2.0,
   "cost": "{1}{U}",
   "image": "https://cards.scryfall.io/normal/front/f/0/f0f818d7-320c-47b9-a083-40007f3d91ea.jpg?1783911291",
   "artist": null,
   "text": "Devoid (This card has no color.)\nFlying\nWhenever you draw your second card each turn, create a 0/1 colorless Eldrazi Spawn creature token with \"Sacrifice this token: Add {C}.\"",
   "type": "Creature",
   "type_line": "Creature — Eldrazi Faerie Rogue",
   "price": 0.28,
   "pt": "2/1",
   "written": "",
   "jobs": [
    {
     "key": "ramp_explosive",
     "label": "Burst ramp",
     "why": "it keeps making Treasures",
     "sure": true
    },
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "it keeps making Treasures",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Enigma Thief": {
   "name": "Enigma Thief",
   "qty": 1,
   "mv": 7.0,
   "cost": "{5}{U}{U}",
   "image": "https://cards.scryfall.io/normal/front/3/5/3536a97f-565b-45c6-a54b-96afd2a268ec.jpg?1783929495",
   "artist": null,
   "text": "Prowl {3}{U} (You may cast this spell for its prowl cost if you dealt combat damage to a player this turn with a Sphinx or Rogue.)\nFlying\nWhen this creature enters, for each opponent, return up to one target nonland permanent that player controls to its owner's hand.",
   "type": "Creature",
   "type_line": "Creature — Sphinx Rogue",
   "price": 0.4,
   "pt": "5/5",
   "written": "",
   "jobs": [
    {
     "key": "mass",
     "label": "Table-wide effect",
     "why": "answers a card from each opponent",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Drown in the Loch": {
   "name": "Drown in the Loch",
   "qty": 1,
   "mv": 2.0,
   "cost": "{U}{B}",
   "image": "https://cards.scryfall.io/normal/front/e/b/eb7b9762-740b-4c1c-a411-20dbf023aea5.jpg?1783922399",
   "artist": null,
   "text": "Choose one —\n• Counter target spell with mana value less than or equal to the number of cards in its controller's graveyard.\n• Destroy target creature with mana value less than or equal to the number of cards in its controller's graveyard.",
   "type": "Instant",
   "type_line": "Instant",
   "price": 1.7,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "targeted",
     "label": "Removal",
     "why": "answers one of their cards",
     "sure": true
    },
    {
     "key": "protection",
     "label": "Protection",
     "why": "counters what would hurt you",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "counters what would hurt you",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Grim Hireling": {
   "name": "Grim Hireling",
   "qty": 1,
   "mv": 4.0,
   "cost": "{3}{B}",
   "image": "https://cards.scryfall.io/normal/front/3/8/38326f48-548c-4b18-9ad2-0b7c23385deb.jpg?1783922451",
   "artist": null,
   "text": "Whenever one or more creatures you control deal combat damage to a player, create two Treasure tokens.\n{B}, Sacrifice X Treasures: Target creature gets -X/-X until end of turn. Activate only as a sorcery.",
   "type": "Creature",
   "type_line": "Creature — Tiefling Rogue",
   "price": 12.27,
   "pt": "3/2",
   "written": "",
   "jobs": [
    {
     "key": "ramp_explosive",
     "label": "Burst ramp",
     "why": "it keeps making Treasures",
     "sure": true
    },
    {
     "key": "targeted",
     "label": "Removal",
     "why": "answers one of their cards",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "it keeps making Treasures",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Rankle, Master of Pranks": {
   "name": "Rankle, Master of Pranks",
   "qty": 1,
   "mv": 4.0,
   "cost": "{2}{B}{B}",
   "image": "https://cards.scryfall.io/normal/front/4/8/4821d865-2a46-4611-ab93-1a9fdde08302.jpg?1783911926",
   "artist": null,
   "text": "Flying, haste\nWhenever Rankle deals combat damage to a player, choose any number —\n• Each player discards a card.\n• Each player loses 1 life and draws a card.\n• Each player sacrifices a creature of their choice.",
   "type": "Creature",
   "type_line": "Legendary Creature — Faerie Rogue",
   "price": 2.67,
   "pt": "3/3",
   "written": "",
   "jobs": [
    {
     "key": "ca_independent",
     "label": "Card advantage that works on its own",
     "why": "draws cards again and again on its own",
     "sure": true
    },
    {
     "key": "mass",
     "label": "Table-wide effect",
     "why": "makes every opponent sacrifice",
     "sure": false
    },
    {
     "key": "closer",
     "label": "Way to close the game",
     "why": "hurts opponents without attacking",
     "sure": true
    },
    {
     "key": "closer_team",
     "label": "Closes with your whole team",
     "why": "hurts opponents without attacking",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "hurts opponents without attacking",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Soul Manipulation": {
   "name": "Soul Manipulation",
   "qty": 1,
   "mv": 3.0,
   "cost": "{1}{U}{B}",
   "image": "https://cards.scryfall.io/normal/front/8/c/8c052464-0e9c-4ac6-af50-ef81711972c8.jpg?1783929455",
   "artist": null,
   "text": "Choose one or both —\n• Counter target creature spell.\n• Return target creature card from your graveyard to your hand.",
   "type": "Instant",
   "type_line": "Instant",
   "price": 0.31,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "targeted",
     "label": "Removal",
     "why": "removal is one of its modes",
     "sure": false
    },
    {
     "key": "protection",
     "label": "Protection",
     "why": "counters what would hurt you",
     "sure": true
    },
    {
     "key": "recursion",
     "label": "Recursion",
     "why": "brings cards back from your graveyard",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "counters what would hurt you",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Feed the Swarm": {
   "name": "Feed the Swarm",
   "qty": 1,
   "mv": 2.0,
   "cost": "{1}{B}",
   "image": "https://cards.scryfall.io/normal/front/2/2/2246c098-1071-4cc3-a60a-802406e2827b.jpg?1783904770",
   "artist": null,
   "text": "Destroy target creature or enchantment an opponent controls. You lose life equal to that permanent's mana value.",
   "type": "Sorcery",
   "type_line": "Sorcery",
   "price": 0.24,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "targeted",
     "label": "Removal",
     "why": "answers one of their cards",
     "sure": true
    },
    {
     "key": "targeted_artench",
     "label": "Answers artifacts and enchantments",
     "why": "answers artifacts or enchantments",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Counterspell": {
   "name": "Counterspell",
   "qty": 1,
   "mv": 2.0,
   "cost": "{U}{U}",
   "image": "https://cards.scryfall.io/normal/front/4/f/4f616706-ec97-4923-bb1e-11a69fbaa1f8.jpg?1783909630",
   "artist": null,
   "text": "Counter target spell.",
   "type": "Instant",
   "type_line": "Instant",
   "price": 4.42,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "targeted",
     "label": "Removal",
     "why": "answers one of their cards",
     "sure": true
    },
    {
     "key": "protection",
     "label": "Protection",
     "why": "counters what would hurt you",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "counters what would hurt you",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Price of Fame": {
   "name": "Price of Fame",
   "qty": 1,
   "mv": 4.0,
   "cost": "{3}{B}",
   "image": "https://cards.scryfall.io/normal/front/e/9/e9054114-6740-4e2d-ae40-ccfb5e497d67.jpg?1783913005",
   "artist": null,
   "text": "This spell costs {2} less to cast if it targets a legendary creature.\nDestroy target creature.\nSurveil 2. (Look at the top two cards of your library, then put any number of them into your graveyard and the rest on top of your library in any order.)",
   "type": "Instant",
   "type_line": "Instant",
   "price": 0.29,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "targeted",
     "label": "Removal",
     "why": "answers one of their cards",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Brazen Borrower // Petty Theft": {
   "name": "Brazen Borrower // Petty Theft",
   "qty": 1,
   "mv": 3.0,
   "cost": "{1}{U}{U} // {1}{U}",
   "image": "https://cards.scryfall.io/normal/front/2/5/25d309d6-9e56-441e-bd29-5c903d5221bf.jpg?1783903792",
   "artist": null,
   "text": "Flash\nFlying\nThis creature can block only creatures with flying.\n//\nReturn target nonland permanent an opponent controls to its owner's hand.",
   "type": "Creature",
   "type_line": "Creature — Faerie Rogue // Instant — Adventure",
   "price": 0.53,
   "pt": "3/1",
   "written": "",
   "jobs": [
    {
     "key": "targeted",
     "label": "Removal",
     "why": "answers one of their cards",
     "sure": true
    },
    {
     "key": "targeted_artench",
     "label": "Answers artifacts and enchantments",
     "why": "answers artifacts or enchantments",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Aetherize": {
   "name": "Aetherize",
   "qty": 1,
   "mv": 4.0,
   "cost": "{3}{U}",
   "image": "https://cards.scryfall.io/normal/front/1/e/1e5530fc-0291-4a17-b048-c5d24e6f51d8.jpg?1783909087",
   "artist": null,
   "text": "Return all attacking creatures to their owner's hand.",
   "type": "Instant",
   "type_line": "Instant",
   "price": 0.48,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "mass",
     "label": "Table-wide effect",
     "why": "clears the table's boards",
     "sure": true
    },
    {
     "key": "reset",
     "label": "Full reset",
     "why": "clears creatures off opponents' boards",
     "sure": false
    }
   ],
   "answers": {}
  },
  "In Garruk's Wake": {
   "name": "In Garruk's Wake",
   "qty": 1,
   "mv": 9.0,
   "cost": "{7}{B}{B}",
   "image": "https://cards.scryfall.io/normal/front/5/7/57a6f727-8239-45e6-9dbb-67d2d3c9239d.jpg?1783922445",
   "artist": null,
   "text": "Destroy all creatures you don't control and all planeswalkers you don't control.",
   "type": "Sorcery",
   "type_line": "Sorcery",
   "price": 3.17,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "mass",
     "label": "Table-wide effect",
     "why": "clears the table's boards",
     "sure": true
    },
    {
     "key": "reset",
     "label": "Full reset",
     "why": "clears creatures off opponents' boards",
     "sure": true
    },
    {
     "key": "creature_wipe",
     "label": "Creature wipe",
     "why": "kills creatures across the table",
     "sure": true
    },
    {
     "key": "closer",
     "label": "Way to close the game",
     "why": "clears the way for your team",
     "sure": true
    },
    {
     "key": "closer_team",
     "label": "Closes with your whole team",
     "why": "clears the way for your team",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "clears the way for your team",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Singularity Rupture": {
   "name": "Singularity Rupture",
   "qty": 1,
   "mv": 6.0,
   "cost": "{3}{U}{B}{B}",
   "image": "https://cards.scryfall.io/normal/front/a/3/a34012e3-ec7a-4713-a2c2-f8efff49e364.jpg?1783905925",
   "artist": null,
   "text": "Destroy all creatures, then any number of target players each mill half their library, rounded down.",
   "type": "Sorcery",
   "type_line": "Sorcery",
   "price": 1.64,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "mass",
     "label": "Table-wide effect",
     "why": "clears the table's boards",
     "sure": true
    },
    {
     "key": "reset",
     "label": "Full reset",
     "why": "clears creatures off opponents' boards",
     "sure": true
    },
    {
     "key": "creature_wipe",
     "label": "Creature wipe",
     "why": "kills creatures across the table",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Merfolk Windrobber": {
   "name": "Merfolk Windrobber",
   "qty": 1,
   "mv": 1.0,
   "cost": "{U}",
   "image": "https://cards.scryfall.io/normal/front/1/1/112077b8-1514-4320-a70f-b23f3c7ce18a.jpg?1783929392",
   "artist": null,
   "text": "Flying\nWhenever this creature deals combat damage to a player, that player mills a card. (They put the top card of their library into their graveyard.)\nSacrifice this creature: Draw a card. Activate only if an opponent has eight or more cards in their graveyard.",
   "type": "Creature",
   "type_line": "Creature — Merfolk Rogue",
   "price": 0.16,
   "pt": "1/1",
   "written": "",
   "jobs": [
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "a card for your theme, not upkeep",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Sygg, River Cutthroat": {
   "name": "Sygg, River Cutthroat",
   "qty": 1,
   "mv": 2.0,
   "cost": "{U/B}{U/B}",
   "image": "https://cards.scryfall.io/normal/front/1/b/1b10e23a-7cf5-47dc-9c51-5cbe444a99c7.jpg?1783929454",
   "artist": null,
   "text": "At the beginning of each end step, if an opponent lost 3 or more life this turn, you may draw a card. (Damage causes loss of life.)",
   "type": "Creature",
   "type_line": "Legendary Creature — Merfolk Rogue",
   "price": 3.98,
   "pt": "1/3",
   "written": "",
   "jobs": [
    {
     "key": "ca_independent",
     "label": "Card advantage that works on its own",
     "why": "draws cards again and again on its own",
     "sure": true
    },
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Ghostly Pilferer": {
   "name": "Ghostly Pilferer",
   "qty": 1,
   "mv": 2.0,
   "cost": "{1}{U}",
   "image": "https://cards.scryfall.io/normal/front/2/f/2f6a3605-950d-488b-8e4f-e2c339ef48dc.jpg?1783911942",
   "artist": null,
   "text": "Whenever this creature becomes untapped, you may pay {2}. If you do, draw a card.\nWhenever an opponent casts a spell from anywhere other than their hand, draw a card.\nDiscard a card: This creature can't be blocked this turn.",
   "type": "Creature",
   "type_line": "Creature — Spirit Rogue",
   "price": 2.61,
   "pt": "2/1",
   "written": "",
   "jobs": [
    {
     "key": "ca_independent",
     "label": "Card advantage that works on its own",
     "why": "draws cards again and again on its own",
     "sure": true
    },
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Sure-Footed Infiltrator": {
   "name": "Sure-Footed Infiltrator",
   "qty": 1,
   "mv": 4.0,
   "cost": "{3}{U}",
   "image": "https://cards.scryfall.io/normal/front/0/5/0505053c-8a9c-43ed-b44a-b52c56ba4f77.jpg?1783929385",
   "artist": null,
   "text": "Tap another untapped Rogue you control: This creature can't be blocked this turn.\nWhenever this creature deals combat damage to a player, draw a card.",
   "type": "Creature",
   "type_line": "Creature — Merfolk Rogue",
   "price": 0.14,
   "pt": "2/3",
   "written": "",
   "jobs": [
    {
     "key": "ca_engine",
     "label": "Card advantage from your engine",
     "why": "draws cards again and again from what your deck does",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Military Intelligence": {
   "name": "Military Intelligence",
   "qty": 1,
   "mv": 2.0,
   "cost": "{1}{U}",
   "image": "https://cards.scryfall.io/normal/front/2/8/28ba3c56-94f2-4bb3-86e2-e84d5b9fb013.jpg?1783929484",
   "artist": null,
   "text": "Whenever you attack with two or more creatures, draw a card.",
   "type": "Enchantment",
   "type_line": "Enchantment",
   "price": 0.37,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "ca_engine",
     "label": "Card advantage from your engine",
     "why": "draws cards again and again from what your deck does",
     "sure": true
    },
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Looter il-Kor": {
   "name": "Looter il-Kor",
   "qty": 1,
   "mv": 2.0,
   "cost": "{1}{U}",
   "image": "https://cards.scryfall.io/normal/front/7/0/7083c77c-166f-4c6f-a2ca-dd1b877ff5f7.jpg?1783915695",
   "artist": null,
   "text": "Shadow (This creature can block or be blocked by only creatures with shadow.)\nWhenever this creature deals damage to an opponent, draw a card, then discard a card.",
   "type": "Creature",
   "type_line": "Creature — Kor Rogue",
   "price": 0.16,
   "pt": "1/1",
   "written": "",
   "jobs": [
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "a card for your theme, not upkeep",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Reconnaissance Mission": {
   "name": "Reconnaissance Mission",
   "qty": 1,
   "mv": 4.0,
   "cost": "{2}{U}{U}",
   "image": "https://cards.scryfall.io/normal/front/9/f/9fdd83d4-b473-498f-b45e-174f025e1259.jpg?1783903238",
   "artist": null,
   "text": "Whenever a creature you control deals combat damage to a player, you may draw a card.\nCycling {2} ({2}, Discard this card: Draw a card.)",
   "type": "Enchantment",
   "type_line": "Enchantment",
   "price": 0.36,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "ca_engine",
     "label": "Card advantage from your engine",
     "why": "draws cards again and again from what your deck does",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Distant Melody": {
   "name": "Distant Melody",
   "qty": 1,
   "mv": 4.0,
   "cost": "{3}{U}",
   "image": "https://cards.scryfall.io/normal/front/f/1/f1d7e8c9-0936-47eb-8996-309e7a7edcad.jpg?1783911526",
   "artist": null,
   "text": "Choose a creature type. Draw a card for each permanent you control of that type.",
   "type": "Sorcery",
   "type_line": "Sorcery",
   "price": 0.34,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "ca_engine",
     "label": "Card advantage from your engine",
     "why": "nets 2 cards from what your deck does",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Shoreline Looter": {
   "name": "Shoreline Looter",
   "qty": 1,
   "mv": 2.0,
   "cost": "{1}{U}",
   "image": "https://cards.scryfall.io/normal/front/d/5/d5bf8cf0-419a-4dc9-9342-aad55c1af05a.jpg?1783910842",
   "artist": null,
   "text": "This creature can't be blocked.\nThreshold — Whenever this creature deals combat damage to a player, draw a card. Then discard a card unless there are seven or more cards in your graveyard.",
   "type": "Creature",
   "type_line": "Creature — Rat Rogue",
   "price": 0.37,
   "pt": "1/1",
   "written": "",
   "jobs": [
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "a card for your theme, not upkeep",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Bident of Thassa": {
   "name": "Bident of Thassa",
   "qty": 1,
   "mv": 4.0,
   "cost": "{2}{U}{U}",
   "image": "https://cards.scryfall.io/normal/front/9/4/94751d5e-7693-44af-b1b5-e440677dc7a2.jpg?1783913890",
   "artist": null,
   "text": "Whenever a creature you control deals combat damage to a player, you may draw a card.\n{1}{U}, {T}: Creatures your opponents control attack this turn if able.",
   "type": "Artifact",
   "type_line": "Legendary Enchantment Artifact",
   "price": 0.45,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "ca_engine",
     "label": "Card advantage from your engine",
     "why": "draws cards again and again from what your deck does",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Morbid Opportunist": {
   "name": "Morbid Opportunist",
   "qty": 1,
   "mv": 3.0,
   "cost": "{2}{B}",
   "image": "https://cards.scryfall.io/normal/front/0/8/08838865-a9b6-4323-96a2-0d3a7aba9d3d.jpg?1783903784",
   "artist": null,
   "text": "Whenever one or more other creatures die, draw a card. This ability triggers only once each turn.",
   "type": "Creature",
   "type_line": "Creature — Human Rogue",
   "price": 0.32,
   "pt": "1/3",
   "written": "",
   "jobs": [
    {
     "key": "ca_engine",
     "label": "Card advantage from your engine",
     "why": "draws cards again and again from what your deck does",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Faerie Mastermind": {
   "name": "Faerie Mastermind",
   "qty": 1,
   "mv": 2.0,
   "cost": "{1}{U}",
   "image": "https://cards.scryfall.io/normal/front/b/c/bc9a7599-3c7d-4b83-bff3-e3d1f20f1b0f.jpg?1783903820",
   "artist": null,
   "text": "Flash\nFlying\nWhenever an opponent draws their second card each turn, you draw a card.\n{3}{U}: Each player draws a card.",
   "type": "Creature",
   "type_line": "Creature — Faerie Rogue",
   "price": 12.3,
   "pt": "2/1",
   "written": "",
   "jobs": [
    {
     "key": "ca_independent",
     "label": "Card advantage that works on its own",
     "why": "draws cards again and again on its own",
     "sure": true
    },
    {
     "key": "mana_sink",
     "label": "Use for extra mana",
     "why": "an ability you can pay for again and again",
     "sure": true
    },
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "an ability you can pay for again and again",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Swiftfoot Boots": {
   "name": "Swiftfoot Boots",
   "qty": 1,
   "mv": 2.0,
   "cost": "{2}",
   "image": "https://cards.scryfall.io/normal/front/0/3/03f7e9fc-8e59-45c1-90fc-1d04d929b292.jpg?1785759388",
   "artist": null,
   "text": "Equipped creature has hexproof and haste. (It can't be the target of spells or abilities your opponents control. It can attack and {T} no matter when it came under your control.)\nEquip {1} ({1}: Attach to target creature you control. Equip only as a sorcery.)",
   "type": "Artifact",
   "type_line": "Artifact — Equipment",
   "price": null,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "protection",
     "label": "Protection",
     "why": "shields your side",
     "sure": true
    },
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "shields your side",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Soaring Thought-Thief": {
   "name": "Soaring Thought-Thief",
   "qty": 1,
   "mv": 2.0,
   "cost": "{U}{B}",
   "image": "https://cards.scryfall.io/normal/front/0/d/0d73c9c4-8955-499f-8f87-6500b35b4977.jpg?1783929318",
   "artist": null,
   "text": "Flash\nFlying\nAs long as an opponent has eight or more cards in their graveyard, Rogues you control get +1/+0.\nWhenever one or more Rogues you control attack, each opponent mills two cards.",
   "type": "Creature",
   "type_line": "Creature — Human Rogue",
   "price": 0.19,
   "pt": "1/3",
   "written": "",
   "jobs": [
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "a card for your theme, not upkeep",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Slither Blade": {
   "name": "Slither Blade",
   "qty": 1,
   "mv": 1.0,
   "cost": "{U}",
   "image": "https://cards.scryfall.io/normal/front/8/5/859e5ca5-c184-47ee-a2ea-8075847f46d9.jpg?1783911937",
   "artist": null,
   "text": "This creature can't be blocked.",
   "type": "Creature",
   "type_line": "Creature — Snake Rogue",
   "price": 1.45,
   "pt": "1/2",
   "written": "",
   "jobs": [
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "a card for your theme, not upkeep",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Oona's Blackguard": {
   "name": "Oona's Blackguard",
   "qty": 1,
   "mv": 2.0,
   "cost": "{1}{B}",
   "image": "https://cards.scryfall.io/normal/front/4/6/4677d5d1-de04-4631-8fcf-5ff754d701b1.jpg?1783929474",
   "artist": null,
   "text": "Flying\nEach other Rogue creature you control enters with an additional +1/+1 counter on it.\nWhenever a creature you control with a +1/+1 counter on it deals combat damage to a player, that player discards a card.",
   "type": "Creature",
   "type_line": "Creature — Faerie Rogue",
   "price": 0.35,
   "pt": "1/1",
   "written": "",
   "jobs": [
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "a card for your theme, not upkeep",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Expedition Skulker": {
   "name": "Expedition Skulker",
   "qty": 1,
   "mv": 2.0,
   "cost": "{1}{B}",
   "image": "https://cards.scryfall.io/normal/front/2/9/2966b1f0-3d30-4d92-87e5-f39ceacefbd2.jpg?1783929378",
   "artist": null,
   "text": "This creature has deathtouch as long as you control another Rogue. (Any amount of damage it deals to a creature is enough to destroy it.)",
   "type": "Creature",
   "type_line": "Creature — Vampire Rogue",
   "price": 0.07,
   "pt": "2/2",
   "written": "",
   "jobs": [
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "a card for your theme, not upkeep",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Triton Shorestalker": {
   "name": "Triton Shorestalker",
   "qty": 1,
   "mv": 1.0,
   "cost": "{U}",
   "image": "https://cards.scryfall.io/normal/front/5/1/511bff25-3213-42c4-8abd-9eda49f8dc96.jpg?1783911934",
   "artist": null,
   "text": "This creature can't be blocked.",
   "type": "Creature",
   "type_line": "Creature — Merfolk Rogue",
   "price": 0.46,
   "pt": "1/1",
   "written": "",
   "jobs": [
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "a card for your theme, not upkeep",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Thieves' Guild Enforcer": {
   "name": "Thieves' Guild Enforcer",
   "qty": 1,
   "mv": 1.0,
   "cost": "{B}",
   "image": "https://cards.scryfall.io/normal/front/d/f/df99f770-2c39-4025-a8a2-a5890f61eb53.jpg?1783930698",
   "artist": null,
   "text": "Flash\nWhenever this creature or another Rogue you control enters, each opponent mills two cards.\nAs long as an opponent has eight or more cards in their graveyard, this creature gets +2/+1 and has deathtouch.",
   "type": "Creature",
   "type_line": "Creature — Human Rogue",
   "price": 0.33,
   "pt": "1/1",
   "written": "",
   "jobs": [
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "a card for your theme, not upkeep",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Invisible Stalker": {
   "name": "Invisible Stalker",
   "qty": 1,
   "mv": 2.0,
   "cost": "{1}{U}",
   "image": "https://cards.scryfall.io/normal/front/1/4/14d265aa-c1d8-4faa-b282-5c273ab725fd.jpg?1783929486",
   "artist": null,
   "text": "Hexproof (This creature can't be the target of spells or abilities your opponents control.)\nThis creature can't be blocked.",
   "type": "Creature",
   "type_line": "Creature — Human Rogue",
   "price": 1.19,
   "pt": "1/1",
   "written": "",
   "jobs": [
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "a card for your theme, not upkeep",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Nighthawk Scavenger": {
   "name": "Nighthawk Scavenger",
   "qty": 1,
   "mv": 3.0,
   "cost": "{1}{B}{B}",
   "image": "https://cards.scryfall.io/normal/front/4/7/47433ce9-1ac6-4359-a5e4-4ec68490cb0c.jpg?1783911927",
   "artist": null,
   "text": "Flying, deathtouch, lifelink\nNighthawk Scavenger's power is equal to 1 plus the number of card types among cards in your opponents' graveyards.",
   "type": "Creature",
   "type_line": "Creature — Vampire Rogue",
   "price": 0.57,
   "pt": "1+*/3",
   "written": "",
   "jobs": [
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "a card for your theme, not upkeep",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Changeling Outcast": {
   "name": "Changeling Outcast",
   "qty": 1,
   "mv": 1.0,
   "cost": "{B}",
   "image": "https://cards.scryfall.io/normal/front/a/b/ab499df5-ed76-43ad-81b3-70afd0487ccd.jpg?1783911932",
   "artist": null,
   "text": "Changeling (This card is every creature type.)\nThis creature can't block and can't be blocked.",
   "type": "Creature",
   "type_line": "Creature — Shapeshifter",
   "price": 2.38,
   "pt": "1/1",
   "written": "",
   "jobs": [
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "a card for your theme, not upkeep",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Deathcult Rogue": {
   "name": "Deathcult Rogue",
   "qty": 1,
   "mv": 3.0,
   "cost": "{1}{U/B}{U/B}",
   "image": "https://cards.scryfall.io/normal/front/a/4/a4c186d2-e631-4811-83ea-fdb54e730a5d.jpg?1783940095",
   "artist": null,
   "text": "This creature can't be blocked except by Rogues.",
   "type": "Creature",
   "type_line": "Creature — Human Rogue",
   "price": 0.16,
   "pt": "2/2",
   "written": "",
   "jobs": [
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "a card for your theme, not upkeep",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Earwig Squad": {
   "name": "Earwig Squad",
   "qty": 1,
   "mv": 5.0,
   "cost": "{3}{B}{B}",
   "image": "https://cards.scryfall.io/normal/front/c/1/c12759ab-97c7-406a-bf57-eec74839f8f6.jpg?1783939990",
   "artist": null,
   "text": "Prowl {2}{B} (You may cast this for its prowl cost if you dealt combat damage to a player this turn with a Goblin or Rogue.)\nWhen this creature enters, if its prowl cost was paid, search target opponent's library for three cards and exile them. Then that player shuffles.",
   "type": "Creature",
   "type_line": "Creature — Goblin Rogue",
   "price": 0.46,
   "pt": "5/3",
   "written": "",
   "jobs": [
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "a card for your theme, not upkeep",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Faerie Vandal": {
   "name": "Faerie Vandal",
   "qty": 1,
   "mv": 2.0,
   "cost": "{1}{U}",
   "image": "https://cards.scryfall.io/normal/front/7/6/7645247b-e65a-4912-ac22-e6a0fa806dd7.jpg?1783923147",
   "artist": null,
   "text": "Flash (You may cast this spell any time you could cast an instant.)\nFlying\nWhenever you draw your second card each turn, put a +1/+1 counter on this creature.",
   "type": "Creature",
   "type_line": "Creature — Faerie Rogue",
   "price": 0.33,
   "pt": "1/2",
   "written": "",
   "jobs": [
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "a card for your theme, not upkeep",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Marsh Flitter": {
   "name": "Marsh Flitter",
   "qty": 1,
   "mv": 4.0,
   "cost": "{3}{B}",
   "image": "https://cards.scryfall.io/normal/front/6/4/64da2ec1-fca9-4488-8ac7-78d645a8bf62.jpg?1783929476",
   "artist": null,
   "text": "Flying\nWhen this creature enters, create two 1/1 black Goblin Rogue creature tokens.\nSacrifice a Goblin: This creature has base power and toughness 3/3 until end of turn.",
   "type": "Creature",
   "type_line": "Creature — Faerie Rogue",
   "price": 0.16,
   "pt": "1/1",
   "written": "",
   "jobs": [
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "a card for your theme, not upkeep",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Mercurial Spelldancer": {
   "name": "Mercurial Spelldancer",
   "qty": 1,
   "mv": 2.0,
   "cost": "{1}{U}",
   "image": "https://cards.scryfall.io/normal/front/c/f/cf28c75d-1fb3-44cc-b651-5b2830e22add.jpg?1783918060",
   "artist": null,
   "text": "This creature can't be blocked.\nWhenever you cast a noncreature spell, put an oil counter on this creature.\nWhenever this creature deals combat damage to a player, you may remove two oil counters from it. If you do, when you next cast an instant or sorcery spell this turn, copy that spell. You may choose new targets for the copy.",
   "type": "Creature",
   "type_line": "Creature — Phyrexian Rogue",
   "price": 0.41,
   "pt": "2/1",
   "written": "",
   "jobs": [
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "a card for your theme, not upkeep",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Thieving Skydiver": {
   "name": "Thieving Skydiver",
   "qty": 1,
   "mv": 2.0,
   "cost": "{1}{U}",
   "image": "https://cards.scryfall.io/normal/front/0/6/06996ff1-7f57-4e73-940a-a58c4482cadd.jpg?1783911936",
   "artist": null,
   "text": "Kicker {X}. X can't be 0. (You may pay an additional {X} as you cast this spell.)\nFlying\nWhen this creature enters, if it was kicked, gain control of target artifact with mana value X or less. If that artifact is an Equipment, attach it to this creature.",
   "type": "Creature",
   "type_line": "Creature — Merfolk Rogue",
   "price": 0.39,
   "pt": "2/1",
   "written": "",
   "jobs": [
    {
     "key": "targeted",
     "label": "Removal",
     "why": "takes one of their cards",
     "sure": true
    },
    {
     "key": "targeted_artench",
     "label": "Answers artifacts and enchantments",
     "why": "answers artifacts or enchantments",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Blackblade Reforged": {
   "name": "Blackblade Reforged",
   "qty": 1,
   "mv": 2.0,
   "cost": "{2}",
   "image": "https://cards.scryfall.io/normal/front/2/4/240448cd-c308-49ae-9e4b-0c35adc59fba.jpg?1783921401",
   "artist": null,
   "text": "Equipped creature gets +1/+1 for each land you control.\nEquip legendary creature {3}\nEquip {7}",
   "type": "Artifact",
   "type_line": "Legendary Artifact — Equipment",
   "price": 3.34,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "a card for your theme, not upkeep",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Whispersteel Dagger": {
   "name": "Whispersteel Dagger",
   "qty": 1,
   "mv": 3.0,
   "cost": "{2}{B}",
   "image": "https://cards.scryfall.io/normal/front/2/b/2bcf89c2-32cc-4c26-8fe4-8cf54f5a2675.jpg?1783929493",
   "artist": null,
   "text": "Equipped creature gets +2/+0.\nWhenever equipped creature deals combat damage to a player, you may cast a creature spell from that player's graveyard this turn, and you may spend mana as though it were mana of any color to cast that spell.\nEquip {3}",
   "type": "Artifact",
   "type_line": "Artifact — Equipment",
   "price": 0.31,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "a card for your theme, not upkeep",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Cloak and Dagger": {
   "name": "Cloak and Dagger",
   "qty": 1,
   "mv": 2.0,
   "cost": "{2}",
   "image": "https://cards.scryfall.io/normal/front/3/8/38bb3e3c-1a7d-4bc4-b69d-6a8e9f1b3fe7.jpg?1783942775",
   "artist": null,
   "text": "Equipped creature gets +2/+0 and has shroud. (It can't be the target of spells or abilities.)\nWhenever a Rogue creature enters, you may attach this Equipment to it.\nEquip {3}",
   "type": "Artifact",
   "type_line": "Kindred Artifact — Rogue Equipment",
   "price": 1.19,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "protection",
     "label": "Protection",
     "why": "shields your side",
     "sure": true
    },
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "shields your side",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Butch DeLoria, Tunnel Snake": {
   "name": "Butch DeLoria, Tunnel Snake",
   "qty": 1,
   "mv": 2.0,
   "cost": "{1}{B}",
   "image": "https://cards.scryfall.io/normal/front/d/6/d6ed508c-ff2c-444c-8149-34b29e2fbebe.jpg?1783912408",
   "artist": null,
   "text": "Menace (This creature can't be blocked except by two or more creatures.)\nTunnel Snakes Rule! — Whenever Butch DeLoria attacks, it gets +1/+1 until end of turn for each other Rogue and/or Snake you control.\n{1}{B}: Put a menace counter on another target creature. It becomes a Rogue in addition to its other types.",
   "type": "Creature",
   "type_line": "Legendary Creature — Human Rogue",
   "price": 0.31,
   "pt": "2/2",
   "written": "",
   "jobs": [
    {
     "key": "mana_sink",
     "label": "Use for extra mana",
     "why": "an ability you can pay for again and again",
     "sure": true
    },
    {
     "key": "proactive",
     "label": "Early play",
     "why": "something to do on turn one or two",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "an ability you can pay for again and again",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Scytheclaw": {
   "name": "Scytheclaw",
   "qty": 1,
   "mv": 5.0,
   "cost": "{5}",
   "image": "https://cards.scryfall.io/normal/front/a/1/a1fc07f5-170f-43a1-9f65-a3f702655226.jpg?1783915591",
   "artist": null,
   "text": "Living weapon (When this Equipment enters, create a 0/0 black Phyrexian Germ creature token, then attach this to it.)\nEquipped creature gets +1/+1.\nWhenever equipped creature deals combat damage to a player, that player loses half their life, rounded up.\nEquip {3}",
   "type": "Artifact",
   "type_line": "Artifact — Equipment",
   "price": 0.34,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "closer",
     "label": "Way to close the game",
     "why": "hurts opponents without attacking",
     "sure": true
    },
    {
     "key": "finisher",
     "label": "Wins the game",
     "why": "hurts opponents without attacking",
     "sure": false
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "hurts opponents without attacking",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Bonehoard": {
   "name": "Bonehoard",
   "qty": 1,
   "mv": 4.0,
   "cost": "{4}",
   "image": "https://cards.scryfall.io/normal/front/5/7/57c0258f-f464-4f52-b234-ba44a76d932a.jpg?1783923942",
   "artist": null,
   "text": "Living weapon (When this Equipment enters, create a 0/0 black Phyrexian Germ creature token, then attach this to it.)\nEquipped creature gets +X/+X, where X is the number of creature cards in all graveyards.\nEquip {2}",
   "type": "Artifact",
   "type_line": "Artifact — Equipment",
   "price": 0.92,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "a card for your theme, not upkeep",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Shadow Stinger": {
   "name": "Shadow Stinger",
   "qty": 1,
   "mv": 3.0,
   "cost": "{2}{B}",
   "image": "https://cards.scryfall.io/normal/front/0/9/093e0b1e-2cd9-4743-9c0e-b8f3fbc41798.jpg?1783929367",
   "artist": null,
   "text": "Tap another untapped Rogue you control: This creature gains deathtouch until end of turn.\nWhenever this creature deals combat damage to a player, that player mills three cards. (They put the top three cards of their library into their graveyard.)",
   "type": "Creature",
   "type_line": "Creature — Vampire Rogue",
   "price": 0.14,
   "pt": "1/4",
   "written": "",
   "jobs": [
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "a card for your theme, not upkeep",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Varragoth, Bloodsky Sire": {
   "name": "Varragoth, Bloodsky Sire",
   "qty": 1,
   "mv": 3.0,
   "cost": "{2}{B}",
   "image": "https://cards.scryfall.io/normal/front/e/f/efa8dbf0-4e5a-452b-826f-5813e8cd9d85.jpg?1783928237",
   "artist": null,
   "text": "Deathtouch\nBoast — {1}{B}: Target player searches their library for a card, then shuffles and puts that card on top. (Activate only if this creature attacked this turn and only once each turn.)",
   "type": "Creature",
   "type_line": "Legendary Creature — Demon Rogue",
   "price": 4.97,
   "pt": "2/3",
   "written": "",
   "jobs": [
    {
     "key": "mana_sink",
     "label": "Use for extra mana",
     "why": "an ability you can pay for again and again",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "an ability you can pay for again and again",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Rogue's Passage": {
   "name": "Rogue's Passage",
   "qty": 1,
   "mv": 0,
   "cost": "",
   "image": "https://cards.scryfall.io/normal/front/4/4/4493b62b-f354-47ff-9dcf-cc6e29de77c6.jpg?1785497634",
   "artist": null,
   "text": "{T}: Add {C}.\n{4}, {T}: Target creature can't be blocked this turn.",
   "type": "Land",
   "type_line": "Land",
   "price": 0.77,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "mana_sink",
     "label": "Use for extra mana",
     "why": "an ability you can pay for again and again",
     "sure": true
    },
    {
     "key": "plan",
     "label": "Part of the plan",
     "why": "an ability you can pay for again and again",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Drowned Catacomb": {
   "name": "Drowned Catacomb",
   "qty": 1,
   "mv": 0,
   "cost": "",
   "image": "https://cards.scryfall.io/normal/front/4/a/4acb0f92-74be-40e8-b70e-61c4aaaeb47b.jpg?1789599912",
   "artist": null,
   "text": "This land enters tapped unless you control an Island or a Swamp.\n{T}: Add {U} or {B}.",
   "type": "Land",
   "type_line": "Land",
   "price": 0.41,
   "pt": null,
   "written": "",
   "jobs": [],
   "answers": {}
  },
  "Dimir Aqueduct": {
   "name": "Dimir Aqueduct",
   "qty": 1,
   "mv": 0,
   "cost": "",
   "image": "https://cards.scryfall.io/normal/front/8/4/84bf9d60-64b8-4209-acfe-e07eefc6bf1f.jpg?1783909578",
   "artist": null,
   "text": "This land enters tapped.\nWhen this land enters, return a land you control to its owner's hand.\n{T}: Add {U}{B}.",
   "type": "Land",
   "type_line": "Land",
   "price": 0.37,
   "pt": null,
   "written": "",
   "jobs": [],
   "answers": {}
  },
  "Choked Estuary": {
   "name": "Choked Estuary",
   "qty": 1,
   "mv": 0,
   "cost": "",
   "image": "https://cards.scryfall.io/normal/front/0/c/0c37e84e-e7e0-4dfe-bf17-daeb2e434861.jpg?1783903208",
   "artist": null,
   "text": "As this land enters, you may reveal an Island or Swamp card from your hand. If you don't, this land enters tapped.\n{T}: Add {U} or {B}.",
   "type": "Land",
   "type_line": "Land",
   "price": 0.35,
   "pt": null,
   "written": "",
   "jobs": [],
   "answers": {}
  },
  "Darkwater Catacombs": {
   "name": "Darkwater Catacombs",
   "qty": 1,
   "mv": 0,
   "cost": "",
   "image": "https://cards.scryfall.io/normal/front/0/3/03fbf51d-f622-4629-a228-a03ce7caf500.jpg?1783906991",
   "artist": null,
   "text": "{1}, {T}: Add {U}{B}.",
   "type": "Land",
   "type_line": "Land",
   "price": 0.33,
   "pt": null,
   "written": "",
   "jobs": [],
   "answers": {}
  },
  "Bojuka Bog": {
   "name": "Bojuka Bog",
   "qty": 1,
   "mv": 0,
   "cost": "",
   "image": "https://cards.scryfall.io/normal/front/5/5/55b5b094-9d2d-4d96-b90c-78fecdae725a.jpg?1783903734",
   "artist": null,
   "text": "This land enters tapped.\nWhen this land enters, exile target player's graveyard.\n{T}: Add {B}.",
   "type": "Land",
   "type_line": "Land",
   "price": 1.43,
   "pt": null,
   "written": "",
   "jobs": [
    {
     "key": "targeted",
     "label": "Removal",
     "why": "answers one of their cards",
     "sure": true
    },
    {
     "key": "targeted_graveyard",
     "label": "Answers graveyards",
     "why": "answers a graveyard",
     "sure": true
    }
   ],
   "answers": {}
  },
  "Underground River": {
   "name": "Underground River",
   "qty": 1,
   "mv": 0,
   "cost": "",
   "image": "https://cards.scryfall.io/normal/front/e/8/e8b05f37-815f-4854-bf82-ca544ca67532.jpg?1789599935",
   "artist": null,
   "text": "{T}: Add {C}.\n{T}: Add {U} or {B}. This land deals 1 damage to you.",
   "type": "Land",
   "type_line": "Land",
   "price": 0.54,
   "pt": null,
   "written": "",
   "jobs": [],
   "answers": {}
  },
  "Temple of Deceit": {
   "name": "Temple of Deceit",
   "qty": 1,
   "mv": 0,
   "cost": "",
   "image": "https://cards.scryfall.io/normal/front/e/1/e18748ce-e52e-4cd1-89d4-cd2578a0d574.jpg?1783908897",
   "artist": null,
   "text": "This land enters tapped.\nWhen this land enters, scry 1. (Look at the top card of your library. You may put that card on the bottom.)\n{T}: Add {U} or {B}.",
   "type": "Land",
   "type_line": "Land",
   "price": 0.19,
   "pt": null,
   "written": "",
   "jobs": [],
   "answers": {}
  },
  "Reliquary Tower": {
   "name": "Reliquary Tower",
   "qty": 1,
   "mv": 0,
   "cost": "",
   "image": "https://cards.scryfall.io/normal/front/e/2/e2a27742-08c1-4153-af7f-25a7a98f585e.jpg?1783903721",
   "artist": null,
   "text": "You have no maximum hand size.\n{T}: Add {C}.",
   "type": "Land",
   "type_line": "Land",
   "price": 5.08,
   "pt": null,
   "written": "",
   "jobs": [],
   "answers": {}
  },
  "Tainted Isle": {
   "name": "Tainted Isle",
   "qty": 1,
   "mv": 0,
   "cost": "",
   "image": "https://cards.scryfall.io/normal/front/7/0/70e8e7e2-e9ea-4358-805e-c5110c8d8443.jpg?1783909566",
   "artist": null,
   "text": "{T}: Add {C}.\n{T}: Add {U} or {B}. Activate only if you control a Swamp.",
   "type": "Land",
   "type_line": "Land",
   "price": 2.08,
   "pt": null,
   "written": "",
   "jobs": [],
   "answers": {}
  },
  "Terramorphic Expanse": {
   "name": "Terramorphic Expanse",
   "qty": 1,
   "mv": 0,
   "cost": "",
   "image": "https://cards.scryfall.io/normal/front/a/8/a81f924b-0527-4311-8120-9bfff71524f6.jpg?1783903191",
   "artist": null,
   "text": "{T}, Sacrifice this land: Search your library for a basic land card, put it onto the battlefield tapped, then shuffle.",
   "type": "Land",
   "type_line": "Land",
   "price": 0.32,
   "pt": null,
   "written": "",
   "jobs": [],
   "answers": {}
  },
  "Fetid Pools": {
   "name": "Fetid Pools",
   "qty": 1,
   "mv": 0,
   "cost": "",
   "image": "https://cards.scryfall.io/normal/front/5/f/5fa4556f-2fdc-42e6-98cb-291cee2ca3ac.jpg?1783903202",
   "artist": null,
   "text": "({T}: Add {U} or {B}.)\nThis land enters tapped.\nCycling {2} ({2}, Discard this card: Draw a card.)",
   "type": "Land",
   "type_line": "Land — Island Swamp",
   "price": 0.29,
   "pt": null,
   "written": "",
   "jobs": [],
   "answers": {}
  },
  "Dismal Backwater": {
   "name": "Dismal Backwater",
   "qty": 1,
   "mv": 0,
   "cost": "",
   "image": "https://cards.scryfall.io/normal/front/0/8/082b52c9-c46e-44d3-b723-546ba528e07b.jpg?1783907280",
   "artist": null,
   "text": "This land enters tapped.\nWhen this land enters, you gain 1 life.\n{T}: Add {U} or {B}.",
   "type": "Land",
   "type_line": "Land",
   "price": 0.16,
   "pt": null,
   "written": "",
   "jobs": [],
   "answers": {}
  },
  "Jwar Isle Refuge": {
   "name": "Jwar Isle Refuge",
   "qty": 1,
   "mv": 0,
   "cost": "",
   "image": "https://cards.scryfall.io/normal/front/6/d/6d103181-25a1-4928-ac37-adf11038d5b5.jpg?1783929441",
   "artist": null,
   "text": "This land enters tapped.\nWhen this land enters, you gain 1 life.\n{T}: Add {U} or {B}.",
   "type": "Land",
   "type_line": "Land",
   "price": 0.4,
   "pt": null,
   "written": "",
   "jobs": [],
   "answers": {}
  },
  "Shipwreck Marsh": {
   "name": "Shipwreck Marsh",
   "qty": 1,
   "mv": 0,
   "cost": "",
   "image": "https://cards.scryfall.io/normal/front/9/e/9e944c5b-68ac-4a30-bbd4-09a4288319ce.jpg?1788878245",
   "artist": null,
   "text": "This land enters tapped unless you control two or more other lands.\n{T}: Add {U} or {B}.",
   "type": "Land",
   "type_line": "Land",
   "price": 1.48,
   "pt": null,
   "written": "",
   "jobs": [],
   "answers": {}
  },
  "Island": {
   "name": "Island",
   "qty": 10,
   "mv": 0,
   "cost": "",
   "image": "https://cards.scryfall.io/normal/front/1/3/1335d293-3dd2-4f13-bd2c-22181f4528ee.jpg?1791578424",
   "artist": null,
   "text": "({T}: Add {U}.)",
   "type": "Land",
   "type_line": "Basic Land — Island",
   "price": null,
   "pt": null,
   "written": "",
   "jobs": [],
   "answers": {}
  },
  "Swamp": {
   "name": "Swamp",
   "qty": 8,
   "mv": 0,
   "cost": "",
   "image": "https://cards.scryfall.io/normal/front/b/2/b233b117-9369-45c1-80c5-cc857386b6be.jpg?1791578437",
   "artist": null,
   "text": "({T}: Add {B}.)",
   "type": "Land",
   "type_line": "Basic Land — Swamp",
   "price": null,
   "pt": null,
   "written": "",
   "jobs": [],
   "answers": {}
  }
 },
 "job_names": {
  "ramp_early": "Fast ramp",
  "ramp_scaling": "Scaling ramp",
  "ramp_explosive": "Burst ramp",
  "ca_engine": "Card advantage from your engine",
  "ca_independent": "Card advantage that works on its own",
  "ca_rebuild": "Card advantage that rebuilds after a wipe",
  "targeted": "Removal",
  "targeted_artench": "Answers artifacts and enchantments",
  "targeted_land": "Answers lands",
  "targeted_graveyard": "Answers graveyards",
  "mass": "Table-wide effect",
  "reset": "Full reset",
  "creature_wipe": "Creature wipe",
  "protection": "Protection",
  "recursion": "Recursion",
  "mana_sink": "Use for extra mana",
  "finisher": "Wins the game",
  "closer": "Way to close the game",
  "closer_team": "Closes with your whole team",
  "proactive": "Early play",
  "tutor": "Tutor",
  "extra_turn": "Extra turn",
  "land_denial": "Denies everyone's lands",
  "plan": "Part of the plan",
  "bucket:bodies": "Creatures to sacrifice",
  "bucket:outlets": "Ways to sacrifice them",
  "bucket:payoffs": "Payoffs for creatures dying",
  "bucket:enhancers": "Cards that multiply the engine"
 },
 "jobs_here": [
  "ca_engine",
  "ca_independent",
  "ca_rebuild",
  "closer",
  "closer_team",
  "creature_wipe",
  "extra_turn",
  "finisher",
  "land_denial",
  "mana_sink",
  "mass",
  "plan",
  "proactive",
  "protection",
  "ramp_early",
  "ramp_explosive",
  "ramp_scaling",
  "recursion",
  "reset",
  "targeted",
  "targeted_artench",
  "targeted_graveyard",
  "targeted_land",
  "tutor"
 ],
 "primer": "3.1",
 "settings": {
  "bracket": 3,
  "role": "core_engine",
  "module": null,
  "profile": "P1",
  "ladder": "A",
  "overlap": {}
 },
 "id": "sample",
 "name": "Anowon, the Ruin Thief",
 "can_undo": false,
 "updated": 0,
 "decklist": "Commander\n1 Anowon, the Ruin Thief\n\nDeck\n1 Command Tower\n1 Sol Ring\n1 Arcane Signet\n1 Sunken Hollow\n1 Path of Ancestry\n1 Exotic Orchard\n1 Talisman of Dominance\n1 Evolving Wilds\n1 Frogtosser Banneret\n1 Zareth San, the Trickster\n1 Dimir Signet\n1 Mind Stone\n1 Commander's Sphere\n1 Fellwar Stone\n1 Prosperous Thief\n1 The Water Crystal\n1 Mari, the Killing Quill\n1 Emrakul's Messenger\n1 Enigma Thief\n1 Drown in the Loch\n1 Grim Hireling\n1 Rankle, Master of Pranks\n1 Soul Manipulation\n1 Feed the Swarm\n1 Counterspell\n1 Price of Fame\n1 Brazen Borrower // Petty Theft\n1 Aetherize\n1 In Garruk's Wake\n1 Singularity Rupture\n1 Merfolk Windrobber\n1 Sygg, River Cutthroat\n1 Ghostly Pilferer\n1 Sure-Footed Infiltrator\n1 Military Intelligence\n1 Looter il-Kor\n1 Reconnaissance Mission\n1 Distant Melody\n1 Shoreline Looter\n1 Bident of Thassa\n1 Morbid Opportunist\n1 Faerie Mastermind\n1 Swiftfoot Boots\n1 Soaring Thought-Thief\n1 Slither Blade\n1 Oona's Blackguard\n1 Expedition Skulker\n1 Triton Shorestalker\n1 Thieves' Guild Enforcer\n1 Invisible Stalker\n1 Nighthawk Scavenger\n1 Changeling Outcast\n1 Deathcult Rogue\n1 Earwig Squad\n1 Faerie Vandal\n1 Marsh Flitter\n1 Mercurial Spelldancer\n1 Thieving Skydiver\n1 Blackblade Reforged\n1 Whispersteel Dagger\n1 Cloak and Dagger\n1 Butch DeLoria, Tunnel Snake\n1 Scytheclaw\n1 Bonehoard\n1 Shadow Stinger\n1 Varragoth, Bloodsky Sire\n1 Rogue's Passage\n1 Drowned Catacomb\n1 Dimir Aqueduct\n1 Choked Estuary\n1 Darkwater Catacombs\n1 Bojuka Bog\n1 Underground River\n1 Temple of Deceit\n1 Reliquary Tower\n1 Tainted Isle\n1 Terramorphic Expanse\n1 Fetid Pools\n1 Dismal Backwater\n1 Jwar Isle Refuge\n1 Shipwreck Marsh\n10 Island\n8 Swamp",
 "changes": []
} as unknown as AuditPayload
