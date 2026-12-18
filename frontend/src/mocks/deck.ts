// Mock data for the static deck builder screen (Phase 3). A real Precon-mode build of this commander, exported
// once on 2026-12-18. No screen reads the API yet. Replace with the /api client after the layout is approved.

export type DeckCard = {
  name: string
  manaCost: string
  mv: number
  typeLine: string
  type: string
  text: string
  pt: string | null
  price: number | null
  image: string | null
  job: string
  qty?: number
  why?: string
  /** The same reasons, split up for display: the top three reasons, each tagged with its kind, and numbers with a 0-1 share for the bar. */
  reasons?: { text: string; tag: string }[]
  stats?: { label: string; value: string; share: number }[]
  source?: string
}

export type Comparison = { metric: string; value: number; low: number; high: number; median: number; flag: "ok" | "low" | "high" }
export type CurveRow = { mv: string; deck: number; precon: number }

export const deck: {
  commander: Omit<DeckCard, "job">
  colors: string
  theme: string
  bracket: number
  cards: DeckCard[]
  swaps: Record<string, DeckCard[]>
  curve: CurveRow[]
  comparison: Comparison[]
} = {
  "commander": {
    "name": "Anowon, the Ruin Thief",
    "manaCost": "{2}{U}{B}",
    "mv": 4,
    "typeLine": "Legendary Creature — Vampire Rogue",
    "type": "Creature",
    "text": "Other Rogues you control get +1/+1.\nWhenever one or more Rogues you control deal combat damage to a player, that player mills a card for each 1 damage dealt to them. If the player mills at least one creature card this way, you draw a card. (To mill a card, a player puts the top card of their library into their graveyard.)",
    "pt": "2/4",
    "price": 0.49,
    "image": "https://cards.scryfall.io/normal/front/b/c/bca84fc4-4710-44c8-b90a-73ef888714d8.jpg?1783929494"
  },
  "colors": "UB",
  "theme": "mill",
  "bracket": 2,
  "cards": [
    {
      "name": "Command Tower",
      "manaCost": "",
      "mv": 0,
      "typeLine": "Land",
      "type": "Land",
      "text": "{T}: Add one mana of any color in your commander's color identity.",
      "pt": null,
      "price": 0.25,
      "qty": 1,
      "job": "Lands",
      "why": "WotC auto-include: in 98% of modern precons in these colors",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/1/a/1ac6cb62-45da-4e9a-84c6-09e6eacf0664.jpg?1789644465",
      "reasons": [
        {
          "text": "Wizards puts it in nearly every precon",
          "tag": "Staple"
        }
      ],
      "stats": [
        {
          "label": "Modern Wizards precons in these colors that run it",
          "value": "98%",
          "share": 0.98
        }
      ]
    },
    {
      "name": "Sol Ring",
      "manaCost": "{1}",
      "mv": 1,
      "typeLine": "Artifact",
      "type": "Artifact",
      "text": "{T}: Add {C}{C}.",
      "pt": null,
      "price": 1.42,
      "qty": 1,
      "job": "Ramp",
      "why": "WotC auto-include: in 100% of modern precons in these colors",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/8/e/8ee443cc-e17a-493b-9c93-1f9e141a30e4.jpg?1789644446",
      "reasons": [
        {
          "text": "Wizards puts it in nearly every precon",
          "tag": "Staple"
        }
      ],
      "stats": [
        {
          "label": "Modern Wizards precons in these colors that run it",
          "value": "100%",
          "share": 1.0
        }
      ]
    },
    {
      "name": "Arcane Signet",
      "manaCost": "{2}",
      "mv": 2,
      "typeLine": "Artifact",
      "type": "Artifact",
      "text": "{T}: Add one mana of any color in your commander's color identity.",
      "pt": null,
      "price": 0.54,
      "qty": 1,
      "job": "Ramp",
      "why": "WotC auto-include: in 98% of modern precons in these colors",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/c/6/c6b6117c-faab-4bbb-b851-07bd8061ef03.jpg?1789644435",
      "reasons": [
        {
          "text": "Wizards puts it in nearly every precon",
          "tag": "Staple"
        }
      ],
      "stats": [
        {
          "label": "Modern Wizards precons in these colors that run it",
          "value": "98%",
          "share": 0.98
        }
      ]
    },
    {
      "name": "Sunken Hollow",
      "manaCost": "",
      "mv": 0,
      "typeLine": "Land — Island Swamp",
      "type": "Land",
      "text": "({T}: Add {U} or {B}.)\nThis land enters tapped unless you control two or more basic lands.",
      "pt": null,
      "price": 0.33,
      "qty": 1,
      "job": "Lands",
      "why": "WotC auto-include: in 77% of modern precons in these colors",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/3/a/3a8eef9b-9b03-42cd-a27a-07021bf0b33f.jpg?1783903191",
      "reasons": [
        {
          "text": "Wizards puts it in nearly every precon",
          "tag": "Staple"
        }
      ],
      "stats": [
        {
          "label": "Modern Wizards precons in these colors that run it",
          "value": "77%",
          "share": 0.77
        }
      ]
    },
    {
      "name": "Path of Ancestry",
      "manaCost": "",
      "mv": 0,
      "typeLine": "Land",
      "type": "Land",
      "text": "This land enters tapped.\n{T}: Add one mana of any color in your commander's color identity. When that mana is spent to cast a creature spell that shares a creature type with your commander, scry 1. (Look at the top card of your library. You may put that card on the bottom.)",
      "pt": null,
      "price": null,
      "qty": 1,
      "job": "Lands",
      "why": "WotC auto-include: in 69% of modern precons in these colors",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/b/1/b1aaa7b0-1cac-4a92-b880-7ef1ac00618f.jpg?1785759407",
      "reasons": [
        {
          "text": "Wizards puts it in nearly every precon",
          "tag": "Staple"
        }
      ],
      "stats": [
        {
          "label": "Modern Wizards precons in these colors that run it",
          "value": "69%",
          "share": 0.69
        }
      ]
    },
    {
      "name": "Exotic Orchard",
      "manaCost": "",
      "mv": 0,
      "typeLine": "Land",
      "type": "Land",
      "text": "{T}: Add one mana of any color that a land an opponent controls could produce.",
      "pt": null,
      "price": null,
      "qty": 1,
      "job": "Lands",
      "why": "WotC auto-include: in 81% of modern precons in these colors",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/d/1/d11c5fe0-1528-4c94-a8cc-42bcab9d7487.jpg?1787743263",
      "reasons": [
        {
          "text": "Wizards puts it in nearly every precon",
          "tag": "Staple"
        }
      ],
      "stats": [
        {
          "label": "Modern Wizards precons in these colors that run it",
          "value": "81%",
          "share": 0.81
        }
      ]
    },
    {
      "name": "Talisman of Dominance",
      "manaCost": "{2}",
      "mv": 2,
      "typeLine": "Artifact",
      "type": "Artifact",
      "text": "{T}: Add {C}.\n{T}: Add {U} or {B}. This artifact deals 1 damage to you.",
      "pt": null,
      "price": 0.49,
      "qty": 1,
      "job": "Ramp",
      "why": "WotC auto-include: in 50% of modern precons in these colors",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/7/8/78d5366f-eb6d-4ec1-880b-111872863766.jpg?1789599840",
      "reasons": [
        {
          "text": "Wizards puts it in nearly every precon",
          "tag": "Staple"
        }
      ],
      "stats": [
        {
          "label": "Modern Wizards precons in these colors that run it",
          "value": "50%",
          "share": 0.5
        }
      ]
    },
    {
      "name": "Evolving Wilds",
      "manaCost": "",
      "mv": 0,
      "typeLine": "Land",
      "type": "Land",
      "text": "{T}, Sacrifice this land: Search your library for a basic land card, put it onto the battlefield tapped, then shuffle.",
      "pt": null,
      "price": 0.33,
      "qty": 1,
      "job": "Lands",
      "why": "WotC auto-include: in 53% of modern precons in these colors",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/c/0/c0318a48-30e4-4ef7-be3d-5e561c5ce428.jpg?1783903203",
      "reasons": [
        {
          "text": "Wizards puts it in nearly every precon",
          "tag": "Staple"
        }
      ],
      "stats": [
        {
          "label": "Modern Wizards precons in these colors that run it",
          "value": "53%",
          "share": 0.53
        }
      ]
    },
    {
      "name": "Frogtosser Banneret",
      "manaCost": "{1}{B}",
      "mv": 2,
      "typeLine": "Creature — Goblin Rogue",
      "type": "Creature",
      "text": "Haste\nGoblin spells and Rogue spells you cast cost {1} less to cast.",
      "pt": "1/1",
      "price": 0.34,
      "qty": 1,
      "job": "Ramp",
      "why": "in 72% of Bracket-2 decks; EDHREC synergy +0.79; 73% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/b/e/bec81e20-b644-421a-9c93-5a3dc52eb88b.jpg?1783929477",
      "reasons": [
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "72%",
          "share": 0.72
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+79%",
          "share": 0.79
        },
        {
          "label": "Mill decks that run it",
          "value": "73%",
          "share": 0.73
        }
      ]
    },
    {
      "name": "Zareth San, the Trickster",
      "manaCost": "{3}{U}{B}",
      "mv": 5,
      "typeLine": "Legendary Creature — Merfolk Rogue",
      "type": "Creature",
      "text": "Flash\n{2}{U}{B}, Return an unblocked attacking Rogue you control to its owner's hand: Put this card from your hand onto the battlefield tapped and attacking.\nWhenever Zareth San deals combat damage to a player, you may put target permanent card from that player's graveyard onto the battlefield under your control.",
      "pt": "4/4",
      "price": 0.28,
      "qty": 1,
      "job": "Ramp",
      "why": "Turns the cards Anowon mills into your resources. In 64% of Bracket-2 decks; EDHREC synergy +0.66; 67% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/9/c/9cfe4fbe-277f-410c-9eee-f7617f4cb850.jpg?1783929318",
      "reasons": [
        {
          "text": "Turns the cards Anowon mills into your resources",
          "tag": "Payoff"
        },
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "64%",
          "share": 0.64
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+66%",
          "share": 0.66
        },
        {
          "label": "Mill decks that run it",
          "value": "67%",
          "share": 0.67
        }
      ]
    },
    {
      "name": "Dimir Signet",
      "manaCost": "{2}",
      "mv": 2,
      "typeLine": "Artifact",
      "type": "Artifact",
      "text": "{1}, {T}: Add {U}{B}.",
      "pt": null,
      "price": 0.31,
      "qty": 1,
      "job": "Ramp",
      "why": "in 64% of Bracket-2 decks; 60% of mill-theme decks; WotC staple: in 27% of modern precons",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/0/8/0862060d-3198-4eeb-af8c-efeb27f42a99.jpg?1789599833",
      "reasons": [
        {
          "text": "A Wizards staple",
          "tag": "Staple"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "64%",
          "share": 0.64
        },
        {
          "label": "Mill decks that run it",
          "value": "60%",
          "share": 0.6
        },
        {
          "label": "Modern Wizards precons that run it",
          "value": "27%",
          "share": 0.27
        }
      ]
    },
    {
      "name": "Mind Stone",
      "manaCost": "{2}",
      "mv": 2,
      "typeLine": "Artifact",
      "type": "Artifact",
      "text": "{T}: Add {C}.\n{1}, {T}, Sacrifice this artifact: Draw a card.",
      "pt": null,
      "price": null,
      "qty": 1,
      "job": "Ramp",
      "why": "in 37% of Bracket-2 decks; EDHREC synergy +0.12; 32% of mill-theme decks; WotC staple: in 28% of modern precons",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/b/3/b30a8f92-ce42-4b27-a893-bcf97fde228d.jpg?1785759375",
      "reasons": [
        {
          "text": "A Wizards staple",
          "tag": "Staple"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "37%",
          "share": 0.37
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+12%",
          "share": 0.12
        },
        {
          "label": "Mill decks that run it",
          "value": "32%",
          "share": 0.32
        },
        {
          "label": "Modern Wizards precons that run it",
          "value": "28%",
          "share": 0.28
        }
      ]
    },
    {
      "name": "Commander's Sphere",
      "manaCost": "{3}",
      "mv": 3,
      "typeLine": "Artifact",
      "type": "Artifact",
      "text": "{T}: Add one mana of any color in your commander's color identity.\nSacrifice this artifact: Draw a card.",
      "pt": null,
      "price": 0.3,
      "qty": 1,
      "job": "Ramp",
      "why": "in 31% of Bracket-2 decks; EDHREC synergy +0.16; 25% of mill-theme decks; WotC staple: in 26% of modern precons",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/a/0/a0d50603-e31f-4cd7-b4b6-49847d99eb2e.jpg?1783904531",
      "reasons": [
        {
          "text": "A Wizards staple",
          "tag": "Staple"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "31%",
          "share": 0.31
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+16%",
          "share": 0.16
        },
        {
          "label": "Mill decks that run it",
          "value": "25%",
          "share": 0.25
        },
        {
          "label": "Modern Wizards precons that run it",
          "value": "26%",
          "share": 0.26
        }
      ]
    },
    {
      "name": "Fellwar Stone",
      "manaCost": "{2}",
      "mv": 2,
      "typeLine": "Artifact",
      "type": "Artifact",
      "text": "{T}: Add one mana of any color that a land an opponent controls could produce.",
      "pt": null,
      "price": null,
      "qty": 1,
      "job": "Ramp",
      "why": "in 16% of Bracket-2 decks; 16% of mill-theme decks; WotC staple: in 28% of modern precons",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/3/e/3ef87948-0ad9-4757-a692-2262c8e24367.jpg?1785759354",
      "reasons": [
        {
          "text": "A Wizards staple",
          "tag": "Staple"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "16%",
          "share": 0.16
        },
        {
          "label": "Mill decks that run it",
          "value": "16%",
          "share": 0.16
        },
        {
          "label": "Modern Wizards precons that run it",
          "value": "28%",
          "share": 0.28
        }
      ]
    },
    {
      "name": "Prosperous Thief",
      "manaCost": "{2}{U}",
      "mv": 3,
      "typeLine": "Creature — Human Ninja",
      "type": "Creature",
      "text": "Ninjutsu {1}{U} ({1}{U}, Return an unblocked attacker you control to hand: Put this card onto the battlefield from your hand tapped and attacking.)\nWhenever one or more Ninja or Rogue creatures you control deal combat damage to a player, create a Treasure token. (It's an artifact with \"{T}, Sacrifice this token: Add one mana of any color.\")",
      "pt": "3/2",
      "price": 0.24,
      "qty": 1,
      "job": "Ramp",
      "why": "in 27% of Bracket-2 decks; EDHREC synergy +0.15; 27% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/d/a/da3f683e-5a28-4ae7-b53b-851b957123ba.jpg?1783923897",
      "reasons": [
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "27%",
          "share": 0.27
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+15%",
          "share": 0.15
        },
        {
          "label": "Mill decks that run it",
          "value": "27%",
          "share": 0.27
        }
      ]
    },
    {
      "name": "The Water Crystal",
      "manaCost": "{2}{U}{U}",
      "mv": 4,
      "typeLine": "Legendary Artifact",
      "type": "Artifact",
      "text": "Blue spells you cast cost {1} less to cast.\nIf an opponent would mill one or more cards, they mill that many cards plus four instead.\n{4}{U}{U}, {T}: Each opponent mills cards equal to the number of cards in your hand.",
      "pt": null,
      "price": 4.06,
      "qty": 1,
      "job": "Ramp",
      "why": "More mill on top of Anowon's trigger. In 21% of Bracket-2 decks; EDHREC synergy +0.19; 32% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/e/0/e0af8436-797b-4e1f-b21a-d8e93701c3c9.jpg?1783906626",
      "reasons": [
        {
          "text": "More mill on top of Anowon's trigger",
          "tag": "Payoff"
        },
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "21%",
          "share": 0.21
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+19%",
          "share": 0.19
        },
        {
          "label": "Mill decks that run it",
          "value": "32%",
          "share": 0.32
        }
      ]
    },
    {
      "name": "Mari, the Killing Quill",
      "manaCost": "{1}{B}{B}",
      "mv": 3,
      "typeLine": "Legendary Creature — Vampire Assassin",
      "type": "Creature",
      "text": "Whenever a creature an opponent controls dies, exile it with a hit counter on it.\nAssassins, Mercenaries, and Rogues you control have deathtouch and \"Whenever this creature deals combat damage to a player, you may remove a hit counter from a card that player owns in exile. If you do, draw a card and create two Treasure tokens.\"",
      "pt": "3/2",
      "price": 5.81,
      "qty": 1,
      "job": "Ramp",
      "why": "in 16% of Bracket-2 decks; EDHREC synergy +0.12; 16% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/6/b/6b4b3c1a-671c-422d-a98c-7d750760ca46.jpg?1783911928",
      "reasons": [
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "16%",
          "share": 0.16
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+12%",
          "share": 0.12
        },
        {
          "label": "Mill decks that run it",
          "value": "16%",
          "share": 0.16
        }
      ]
    },
    {
      "name": "Emrakul's Messenger",
      "manaCost": "{1}{U}",
      "mv": 2,
      "typeLine": "Creature — Eldrazi Faerie Rogue",
      "type": "Creature",
      "text": "Devoid (This card has no color.)\nFlying\nWhenever you draw your second card each turn, create a 0/1 colorless Eldrazi Spawn creature token with \"Sacrifice this token: Add {C}.\"",
      "pt": "2/1",
      "price": 0.28,
      "qty": 1,
      "job": "Ramp",
      "why": "Evasive Rogue (flying), so it gets Anowon's trigger through. In 20% of Bracket-2 decks; EDHREC synergy +0.15; 21% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/f/0/f0f818d7-320c-47b9-a083-40007f3d91ea.jpg?1783911291",
      "reasons": [
        {
          "text": "Evasive Rogue (flying), so it gets Anowon's trigger through",
          "tag": "Enabler"
        },
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "20%",
          "share": 0.2
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+15%",
          "share": 0.15
        },
        {
          "label": "Mill decks that run it",
          "value": "21%",
          "share": 0.21
        }
      ]
    },
    {
      "name": "Enigma Thief",
      "manaCost": "{5}{U}{U}",
      "mv": 7,
      "typeLine": "Creature — Sphinx Rogue",
      "type": "Creature",
      "text": "Prowl {3}{U} (You may cast this spell for its prowl cost if you dealt combat damage to a player this turn with a Sphinx or Rogue.)\nFlying\nWhen this creature enters, for each opponent, return up to one target nonland permanent that player controls to its owner's hand.",
      "pt": "5/5",
      "price": 0.4,
      "qty": 1,
      "job": "Removal",
      "why": "Evasive Rogue (flying), so it gets Anowon's trigger through. In 48% of Bracket-2 decks; EDHREC synergy +0.46; 39% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/3/5/3536a97f-565b-45c6-a54b-96afd2a268ec.jpg?1783929495",
      "reasons": [
        {
          "text": "Evasive Rogue (flying), so it gets Anowon's trigger through",
          "tag": "Enabler"
        },
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "48%",
          "share": 0.48
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+46%",
          "share": 0.46
        },
        {
          "label": "Mill decks that run it",
          "value": "39%",
          "share": 0.39
        }
      ]
    },
    {
      "name": "Drown in the Loch",
      "manaCost": "{U}{B}",
      "mv": 2,
      "typeLine": "Instant",
      "type": "Instant",
      "text": "Choose one —\n• Counter target spell with mana value less than or equal to the number of cards in its controller's graveyard.\n• Destroy target creature with mana value less than or equal to the number of cards in its controller's graveyard.",
      "pt": null,
      "price": 1.7,
      "qty": 1,
      "job": "Removal",
      "why": "in 52% of Bracket-2 decks; EDHREC synergy +0.38; 61% of mill-theme decks",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/e/b/eb7b9762-740b-4c1c-a411-20dbf023aea5.jpg?1783922399",
      "reasons": [],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "52%",
          "share": 0.52
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+38%",
          "share": 0.38
        },
        {
          "label": "Mill decks that run it",
          "value": "61%",
          "share": 0.61
        }
      ]
    },
    {
      "name": "Grim Hireling",
      "manaCost": "{3}{B}",
      "mv": 4,
      "typeLine": "Creature — Tiefling Rogue",
      "type": "Creature",
      "text": "Whenever one or more creatures you control deal combat damage to a player, create two Treasure tokens.\n{B}, Sacrifice X Treasures: Target creature gets -X/-X until end of turn. Activate only as a sorcery.",
      "pt": "3/2",
      "price": 12.27,
      "qty": 1,
      "job": "Removal",
      "why": "in 32% of Bracket-2 decks; EDHREC synergy +0.33; 37% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/3/8/38326f48-548c-4b18-9ad2-0b7c23385deb.jpg?1783922451",
      "reasons": [
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "32%",
          "share": 0.32
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+33%",
          "share": 0.33
        },
        {
          "label": "Mill decks that run it",
          "value": "37%",
          "share": 0.37
        }
      ]
    },
    {
      "name": "Rankle, Master of Pranks",
      "manaCost": "{2}{B}{B}",
      "mv": 4,
      "typeLine": "Legendary Creature — Faerie Rogue",
      "type": "Creature",
      "text": "Flying, haste\nWhenever Rankle deals combat damage to a player, choose any number —\n• Each player discards a card.\n• Each player loses 1 life and draws a card.\n• Each player sacrifices a creature of their choice.",
      "pt": "3/3",
      "price": 2.67,
      "qty": 1,
      "job": "Removal",
      "why": "Evasive Rogue (flying), so it gets Anowon's trigger through. In 27% of Bracket-2 decks; EDHREC synergy +0.24; 30% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/4/8/4821d865-2a46-4611-ab93-1a9fdde08302.jpg?1783911926",
      "reasons": [
        {
          "text": "Evasive Rogue (flying), so it gets Anowon's trigger through",
          "tag": "Enabler"
        },
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "27%",
          "share": 0.27
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+24%",
          "share": 0.24
        },
        {
          "label": "Mill decks that run it",
          "value": "30%",
          "share": 0.3
        }
      ]
    },
    {
      "name": "Soul Manipulation",
      "manaCost": "{1}{U}{B}",
      "mv": 3,
      "typeLine": "Instant",
      "type": "Instant",
      "text": "Choose one or both —\n• Counter target creature spell.\n• Return target creature card from your graveyard to your hand.",
      "pt": null,
      "price": 0.31,
      "qty": 1,
      "job": "Removal",
      "why": "in 35% of Bracket-2 decks; EDHREC synergy +0.36; 30% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/8/c/8c052464-0e9c-4ac6-af50-ef81711972c8.jpg?1783929455",
      "reasons": [
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "35%",
          "share": 0.35
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+36%",
          "share": 0.36
        },
        {
          "label": "Mill decks that run it",
          "value": "30%",
          "share": 0.3
        }
      ]
    },
    {
      "name": "Feed the Swarm",
      "manaCost": "{1}{B}",
      "mv": 2,
      "typeLine": "Sorcery",
      "type": "Sorcery",
      "text": "Destroy target creature or enchantment an opponent controls. You lose life equal to that permanent's mana value.",
      "pt": null,
      "price": 0.24,
      "qty": 1,
      "job": "Removal",
      "why": "in 33% of Bracket-2 decks; 32% of mill-theme decks",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/2/2/2246c098-1071-4cc3-a60a-802406e2827b.jpg?1783904770",
      "reasons": [],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "33%",
          "share": 0.33
        },
        {
          "label": "Mill decks that run it",
          "value": "32%",
          "share": 0.32
        }
      ]
    },
    {
      "name": "Counterspell",
      "manaCost": "{U}{U}",
      "mv": 2,
      "typeLine": "Instant",
      "type": "Instant",
      "text": "Counter target spell.",
      "pt": null,
      "price": 4.42,
      "qty": 1,
      "job": "Removal",
      "why": "in 43% of Bracket-2 decks; 49% of mill-theme decks",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/4/f/4f616706-ec97-4923-bb1e-11a69fbaa1f8.jpg?1783909630",
      "reasons": [],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "43%",
          "share": 0.43
        },
        {
          "label": "Mill decks that run it",
          "value": "49%",
          "share": 0.49
        }
      ]
    },
    {
      "name": "Price of Fame",
      "manaCost": "{3}{B}",
      "mv": 4,
      "typeLine": "Instant",
      "type": "Instant",
      "text": "This spell costs {2} less to cast if it targets a legendary creature.\nDestroy target creature.\nSurveil 2. (Look at the top two cards of your library, then put any number of them into your graveyard and the rest on top of your library in any order.)",
      "pt": null,
      "price": 0.29,
      "qty": 1,
      "job": "Removal",
      "why": "Better with a legendary creature, and Anowon is one. In 27% of Bracket-2 decks; EDHREC synergy +0.26; 24% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/e/9/e9054114-6740-4e2d-ae40-ccfb5e497d67.jpg?1783913005",
      "reasons": [
        {
          "text": "Better with a legendary creature, and Anowon is one",
          "tag": "Commander fit"
        },
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "27%",
          "share": 0.27
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+26%",
          "share": 0.26
        },
        {
          "label": "Mill decks that run it",
          "value": "24%",
          "share": 0.24
        }
      ]
    },
    {
      "name": "Brazen Borrower // Petty Theft",
      "manaCost": "{1}{U}{U} // {1}{U}",
      "mv": 3,
      "typeLine": "Creature — Faerie Rogue // Instant — Adventure",
      "type": "Creature",
      "text": "Flash\nFlying\nThis creature can block only creatures with flying.\n//\nReturn target nonland permanent an opponent controls to its owner's hand.",
      "pt": "3/1",
      "price": 0.53,
      "qty": 1,
      "job": "Removal",
      "why": "Evasive Rogue (flying), so it gets Anowon's trigger through. In 23% of Bracket-2 decks; EDHREC synergy +0.19; 25% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/2/5/25d309d6-9e56-441e-bd29-5c903d5221bf.jpg?1783903792",
      "reasons": [
        {
          "text": "Evasive Rogue (flying), so it gets Anowon's trigger through",
          "tag": "Enabler"
        },
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "23%",
          "share": 0.23
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+19%",
          "share": 0.19
        },
        {
          "label": "Mill decks that run it",
          "value": "25%",
          "share": 0.25
        }
      ]
    },
    {
      "name": "Aetherize",
      "manaCost": "{3}{U}",
      "mv": 4,
      "typeLine": "Instant",
      "type": "Instant",
      "text": "Return all attacking creatures to their owner's hand.",
      "pt": null,
      "price": 0.48,
      "qty": 1,
      "job": "Board wipes",
      "why": "in 45% of Bracket-2 decks; EDHREC synergy +0.36; 42% of mill-theme decks",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/1/e/1e5530fc-0291-4a17-b048-c5d24e6f51d8.jpg?1783909087",
      "reasons": [],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "45%",
          "share": 0.45
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+36%",
          "share": 0.36
        },
        {
          "label": "Mill decks that run it",
          "value": "42%",
          "share": 0.42
        }
      ]
    },
    {
      "name": "In Garruk's Wake",
      "manaCost": "{7}{B}{B}",
      "mv": 9,
      "typeLine": "Sorcery",
      "type": "Sorcery",
      "text": "Destroy all creatures you don't control and all planeswalkers you don't control.",
      "pt": null,
      "price": 3.17,
      "qty": 1,
      "job": "Board wipes",
      "why": "in 25% of Bracket-2 decks; EDHREC synergy +0.22; 21% of mill-theme decks",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/5/7/57a6f727-8239-45e6-9dbb-67d2d3c9239d.jpg?1783922445",
      "reasons": [],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "25%",
          "share": 0.25
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+22%",
          "share": 0.22
        },
        {
          "label": "Mill decks that run it",
          "value": "21%",
          "share": 0.21
        }
      ]
    },
    {
      "name": "Singularity Rupture",
      "manaCost": "{3}{U}{B}{B}",
      "mv": 6,
      "typeLine": "Sorcery",
      "type": "Sorcery",
      "text": "Destroy all creatures, then any number of target players each mill half their library, rounded down.",
      "pt": null,
      "price": 1.64,
      "qty": 1,
      "job": "Board wipes",
      "why": "in 18% of Bracket-2 decks; EDHREC synergy +0.11; 29% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/a/3/a34012e3-ec7a-4713-a2c2-f8efff49e364.jpg?1783905925",
      "reasons": [
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "18%",
          "share": 0.18
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+11%",
          "share": 0.11
        },
        {
          "label": "Mill decks that run it",
          "value": "29%",
          "share": 0.29
        }
      ]
    },
    {
      "name": "Merfolk Windrobber",
      "manaCost": "{U}",
      "mv": 1,
      "typeLine": "Creature — Merfolk Rogue",
      "type": "Creature",
      "text": "Flying\nWhenever this creature deals combat damage to a player, that player mills a card. (They put the top card of their library into their graveyard.)\nSacrifice this creature: Draw a card. Activate only if an opponent has eight or more cards in their graveyard.",
      "pt": "1/1",
      "price": 0.16,
      "qty": 1,
      "job": "Card draw",
      "why": "Evasive Rogue (flying), so it gets Anowon's trigger through. In 69% of Bracket-2 decks; EDHREC synergy +0.72; 71% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/1/1/112077b8-1514-4320-a70f-b23f3c7ce18a.jpg?1783929392",
      "reasons": [
        {
          "text": "Evasive Rogue (flying), so it gets Anowon's trigger through",
          "tag": "Enabler"
        },
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "69%",
          "share": 0.69
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+72%",
          "share": 0.72
        },
        {
          "label": "Mill decks that run it",
          "value": "71%",
          "share": 0.71
        }
      ]
    },
    {
      "name": "Sygg, River Cutthroat",
      "manaCost": "{U/B}{U/B}",
      "mv": 2,
      "typeLine": "Legendary Creature — Merfolk Rogue",
      "type": "Creature",
      "text": "At the beginning of each end step, if an opponent lost 3 or more life this turn, you may draw a card. (Damage causes loss of life.)",
      "pt": "1/3",
      "price": 3.98,
      "qty": 1,
      "job": "Card draw",
      "why": "in 66% of Bracket-2 decks; EDHREC synergy +0.72; 75% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/1/b/1b10e23a-7cf5-47dc-9c51-5cbe444a99c7.jpg?1783929454",
      "reasons": [
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "66%",
          "share": 0.66
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+72%",
          "share": 0.72
        },
        {
          "label": "Mill decks that run it",
          "value": "75%",
          "share": 0.75
        }
      ]
    },
    {
      "name": "Ghostly Pilferer",
      "manaCost": "{1}{U}",
      "mv": 2,
      "typeLine": "Creature — Spirit Rogue",
      "type": "Creature",
      "text": "Whenever this creature becomes untapped, you may pay {2}. If you do, draw a card.\nWhenever an opponent casts a spell from anywhere other than their hand, draw a card.\nDiscard a card: This creature can't be blocked this turn.",
      "pt": "2/1",
      "price": 2.61,
      "qty": 1,
      "job": "Card draw",
      "why": "Evasive Rogue (can't be blocked), so it gets Anowon's trigger through. In 45% of Bracket-2 decks; EDHREC synergy +0.44; 46% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/2/f/2f6a3605-950d-488b-8e4f-e2c339ef48dc.jpg?1783911942",
      "reasons": [
        {
          "text": "Evasive Rogue (can't be blocked), so it gets Anowon's trigger through",
          "tag": "Enabler"
        },
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "45%",
          "share": 0.45
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+44%",
          "share": 0.44
        },
        {
          "label": "Mill decks that run it",
          "value": "46%",
          "share": 0.46
        }
      ]
    },
    {
      "name": "Sure-Footed Infiltrator",
      "manaCost": "{3}{U}",
      "mv": 4,
      "typeLine": "Creature — Merfolk Rogue",
      "type": "Creature",
      "text": "Tap another untapped Rogue you control: This creature can't be blocked this turn.\nWhenever this creature deals combat damage to a player, draw a card.",
      "pt": "2/3",
      "price": 0.14,
      "qty": 1,
      "job": "Card draw",
      "why": "Evasive Rogue (can't be blocked), so it gets Anowon's trigger through. In 36% of Bracket-2 decks; EDHREC synergy +0.36; 28% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/0/5/0505053c-8a9c-43ed-b44a-b52c56ba4f77.jpg?1783929385",
      "reasons": [
        {
          "text": "Evasive Rogue (can't be blocked), so it gets Anowon's trigger through",
          "tag": "Enabler"
        },
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "36%",
          "share": 0.36
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+36%",
          "share": 0.36
        },
        {
          "label": "Mill decks that run it",
          "value": "28%",
          "share": 0.28
        }
      ]
    },
    {
      "name": "Military Intelligence",
      "manaCost": "{1}{U}",
      "mv": 2,
      "typeLine": "Enchantment",
      "type": "Enchantment",
      "text": "Whenever you attack with two or more creatures, draw a card.",
      "pt": null,
      "price": 0.37,
      "qty": 1,
      "job": "Card draw",
      "why": "in 39% of Bracket-2 decks; EDHREC synergy +0.41; 35% of mill-theme decks",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/2/8/28ba3c56-94f2-4bb3-86e2-e84d5b9fb013.jpg?1783929484",
      "reasons": [],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "39%",
          "share": 0.39
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+41%",
          "share": 0.41
        },
        {
          "label": "Mill decks that run it",
          "value": "35%",
          "share": 0.35
        }
      ]
    },
    {
      "name": "Looter il-Kor",
      "manaCost": "{1}{U}",
      "mv": 2,
      "typeLine": "Creature — Kor Rogue",
      "type": "Creature",
      "text": "Shadow (This creature can block or be blocked by only creatures with shadow.)\nWhenever this creature deals damage to an opponent, draw a card, then discard a card.",
      "pt": "1/1",
      "price": 0.16,
      "qty": 1,
      "job": "Card draw",
      "why": "Evasive Rogue (shadow), so it gets Anowon's trigger through. In 34% of Bracket-2 decks; EDHREC synergy +0.30; 27% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/7/0/7083c77c-166f-4c6f-a2ca-dd1b877ff5f7.jpg?1783915695",
      "reasons": [
        {
          "text": "Evasive Rogue (shadow), so it gets Anowon's trigger through",
          "tag": "Enabler"
        },
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "34%",
          "share": 0.34
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+30%",
          "share": 0.3
        },
        {
          "label": "Mill decks that run it",
          "value": "27%",
          "share": 0.27
        }
      ]
    },
    {
      "name": "Reconnaissance Mission",
      "manaCost": "{2}{U}{U}",
      "mv": 4,
      "typeLine": "Enchantment",
      "type": "Enchantment",
      "text": "Whenever a creature you control deals combat damage to a player, you may draw a card.\nCycling {2} ({2}, Discard this card: Draw a card.)",
      "pt": null,
      "price": 0.36,
      "qty": 1,
      "job": "Card draw",
      "why": "in 36% of Bracket-2 decks; EDHREC synergy +0.28; 34% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/9/f/9fdd83d4-b473-498f-b45e-174f025e1259.jpg?1783903238",
      "reasons": [
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "36%",
          "share": 0.36
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+28%",
          "share": 0.28
        },
        {
          "label": "Mill decks that run it",
          "value": "34%",
          "share": 0.34
        }
      ]
    },
    {
      "name": "Distant Melody",
      "manaCost": "{3}{U}",
      "mv": 4,
      "typeLine": "Sorcery",
      "type": "Sorcery",
      "text": "Choose a creature type. Draw a card for each permanent you control of that type.",
      "pt": null,
      "price": 0.34,
      "qty": 1,
      "job": "Card draw",
      "why": "in 40% of Bracket-2 decks; EDHREC synergy +0.32; 35% of mill-theme decks",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/f/1/f1d7e8c9-0936-47eb-8996-309e7a7edcad.jpg?1783911526",
      "reasons": [],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "40%",
          "share": 0.4
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+32%",
          "share": 0.32
        },
        {
          "label": "Mill decks that run it",
          "value": "35%",
          "share": 0.35
        }
      ]
    },
    {
      "name": "Shoreline Looter",
      "manaCost": "{1}{U}",
      "mv": 2,
      "typeLine": "Creature — Rat Rogue",
      "type": "Creature",
      "text": "This creature can't be blocked.\nThreshold — Whenever this creature deals combat damage to a player, draw a card. Then discard a card unless there are seven or more cards in your graveyard.",
      "pt": "1/1",
      "price": 0.37,
      "qty": 1,
      "job": "Card draw",
      "why": "Evasive Rogue (can't be blocked), so it gets Anowon's trigger through. In 32% of Bracket-2 decks; EDHREC synergy +0.25; 28% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/d/5/d5bf8cf0-419a-4dc9-9342-aad55c1af05a.jpg?1783910842",
      "reasons": [
        {
          "text": "Evasive Rogue (can't be blocked), so it gets Anowon's trigger through",
          "tag": "Enabler"
        },
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "32%",
          "share": 0.32
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+25%",
          "share": 0.25
        },
        {
          "label": "Mill decks that run it",
          "value": "28%",
          "share": 0.28
        }
      ]
    },
    {
      "name": "Bident of Thassa",
      "manaCost": "{2}{U}{U}",
      "mv": 4,
      "typeLine": "Legendary Enchantment Artifact",
      "type": "Artifact",
      "text": "Whenever a creature you control deals combat damage to a player, you may draw a card.\n{1}{U}, {T}: Creatures your opponents control attack this turn if able.",
      "pt": null,
      "price": 0.45,
      "qty": 1,
      "job": "Card draw",
      "why": "in 34% of Bracket-2 decks; EDHREC synergy +0.25; 30% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/9/4/94751d5e-7693-44af-b1b5-e440677dc7a2.jpg?1783913890",
      "reasons": [
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "34%",
          "share": 0.34
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+25%",
          "share": 0.25
        },
        {
          "label": "Mill decks that run it",
          "value": "30%",
          "share": 0.3
        }
      ]
    },
    {
      "name": "Morbid Opportunist",
      "manaCost": "{2}{B}",
      "mv": 3,
      "typeLine": "Creature — Human Rogue",
      "type": "Creature",
      "text": "Whenever one or more other creatures die, draw a card. This ability triggers only once each turn.",
      "pt": "1/3",
      "price": 0.32,
      "qty": 1,
      "job": "Card draw",
      "why": "in 20% of Bracket-2 decks; EDHREC synergy +0.10; 14% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/0/8/08838865-a9b6-4323-96a2-0d3a7aba9d3d.jpg?1783903784",
      "reasons": [
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "20%",
          "share": 0.2
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+10%",
          "share": 0.1
        },
        {
          "label": "Mill decks that run it",
          "value": "14%",
          "share": 0.14
        }
      ]
    },
    {
      "name": "Faerie Mastermind",
      "manaCost": "{1}{U}",
      "mv": 2,
      "typeLine": "Creature — Faerie Rogue",
      "type": "Creature",
      "text": "Flash\nFlying\nWhenever an opponent draws their second card each turn, you draw a card.\n{3}{U}: Each player draws a card.",
      "pt": "2/1",
      "price": 12.3,
      "qty": 1,
      "job": "Card draw",
      "why": "Evasive Rogue (flying), so it gets Anowon's trigger through. In 26% of Bracket-2 decks; EDHREC synergy +0.21; 36% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/b/c/bc9a7599-3c7d-4b83-bff3-e3d1f20f1b0f.jpg?1783903820",
      "reasons": [
        {
          "text": "Evasive Rogue (flying), so it gets Anowon's trigger through",
          "tag": "Enabler"
        },
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "26%",
          "share": 0.26
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+21%",
          "share": 0.21
        },
        {
          "label": "Mill decks that run it",
          "value": "36%",
          "share": 0.36
        }
      ]
    },
    {
      "name": "Swiftfoot Boots",
      "manaCost": "{2}",
      "mv": 2,
      "typeLine": "Artifact — Equipment",
      "type": "Artifact",
      "text": "Equipped creature has hexproof and haste. (It can't be the target of spells or abilities your opponents control. It can attack and {T} no matter when it came under your control.)\nEquip {1} ({1}: Attach to target creature you control. Equip only as a sorcery.)",
      "pt": null,
      "price": null,
      "qty": 1,
      "job": "Protection",
      "why": "in 18% of Bracket-2 decks; 16% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/0/3/03f7e9fc-8e59-45c1-90fc-1d04d929b292.jpg?1785759388",
      "reasons": [
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "18%",
          "share": 0.18
        },
        {
          "label": "Mill decks that run it",
          "value": "16%",
          "share": 0.16
        }
      ]
    },
    {
      "name": "Soaring Thought-Thief",
      "manaCost": "{U}{B}",
      "mv": 2,
      "typeLine": "Creature — Human Rogue",
      "type": "Creature",
      "text": "Flash\nFlying\nAs long as an opponent has eight or more cards in their graveyard, Rogues you control get +1/+0.\nWhenever one or more Rogues you control attack, each opponent mills two cards.",
      "pt": "1/3",
      "price": 0.19,
      "qty": 1,
      "job": "Theme",
      "why": "Evasive Rogue (flying), so it gets Anowon's trigger through. In 88% of Bracket-2 decks; EDHREC synergy +0.91; 91% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/0/d/0d73c9c4-8955-499f-8f87-6500b35b4977.jpg?1783929318",
      "reasons": [
        {
          "text": "Evasive Rogue (flying), so it gets Anowon's trigger through",
          "tag": "Enabler"
        },
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "88%",
          "share": 0.88
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+91%",
          "share": 0.91
        },
        {
          "label": "Mill decks that run it",
          "value": "91%",
          "share": 0.91
        }
      ]
    },
    {
      "name": "Slither Blade",
      "manaCost": "{U}",
      "mv": 1,
      "typeLine": "Creature — Snake Rogue",
      "type": "Creature",
      "text": "This creature can't be blocked.",
      "pt": "1/2",
      "price": 1.45,
      "qty": 1,
      "job": "Theme",
      "why": "Evasive Rogue (can't be blocked), so it gets Anowon's trigger through. In 78% of Bracket-2 decks; EDHREC synergy +0.72; 78% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/8/5/859e5ca5-c184-47ee-a2ea-8075847f46d9.jpg?1783911937",
      "reasons": [
        {
          "text": "Evasive Rogue (can't be blocked), so it gets Anowon's trigger through",
          "tag": "Enabler"
        },
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "78%",
          "share": 0.78
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+72%",
          "share": 0.72
        },
        {
          "label": "Mill decks that run it",
          "value": "78%",
          "share": 0.78
        }
      ]
    },
    {
      "name": "Oona's Blackguard",
      "manaCost": "{1}{B}",
      "mv": 2,
      "typeLine": "Creature — Faerie Rogue",
      "type": "Creature",
      "text": "Flying\nEach other Rogue creature you control enters with an additional +1/+1 counter on it.\nWhenever a creature you control with a +1/+1 counter on it deals combat damage to a player, that player discards a card.",
      "pt": "1/1",
      "price": 0.35,
      "qty": 1,
      "job": "Theme",
      "why": "Evasive Rogue (flying), so it gets Anowon's trigger through. In 81% of Bracket-2 decks; EDHREC synergy +0.83; 81% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/4/6/4677d5d1-de04-4631-8fcf-5ff754d701b1.jpg?1783929474",
      "reasons": [
        {
          "text": "Evasive Rogue (flying), so it gets Anowon's trigger through",
          "tag": "Enabler"
        },
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "81%",
          "share": 0.81
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+83%",
          "share": 0.83
        },
        {
          "label": "Mill decks that run it",
          "value": "81%",
          "share": 0.81
        }
      ]
    },
    {
      "name": "Expedition Skulker",
      "manaCost": "{1}{B}",
      "mv": 2,
      "typeLine": "Creature — Vampire Rogue",
      "type": "Creature",
      "text": "This creature has deathtouch as long as you control another Rogue. (Any amount of damage it deals to a creature is enough to destroy it.)",
      "pt": "2/2",
      "price": 0.07,
      "qty": 1,
      "job": "Theme",
      "why": "A hidden gem: 51x likelier in these decks than in others that could run it, yet only 6% play it; a fellow Rogue/Vampire",
      "source": "spice",
      "image": "https://cards.scryfall.io/normal/front/2/9/2966b1f0-3d30-4d92-87e5-f39ceacefbd2.jpg?1783929378",
      "reasons": [
        {
          "text": "A hidden gem: 51x likelier in these decks than in others that could run it, yet only 6% play it",
          "tag": "Hidden gem"
        },
        {
          "text": "A fellow Rogue/Vampire",
          "tag": "Tribe"
        }
      ],
      "stats": []
    },
    {
      "name": "Triton Shorestalker",
      "manaCost": "{U}",
      "mv": 1,
      "typeLine": "Creature — Merfolk Rogue",
      "type": "Creature",
      "text": "This creature can't be blocked.",
      "pt": "1/1",
      "price": 0.46,
      "qty": 1,
      "job": "Theme",
      "why": "Evasive Rogue (can't be blocked), so it gets Anowon's trigger through. In 69% of Bracket-2 decks; EDHREC synergy +0.67; 71% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/5/1/511bff25-3213-42c4-8abd-9eda49f8dc96.jpg?1783911934",
      "reasons": [
        {
          "text": "Evasive Rogue (can't be blocked), so it gets Anowon's trigger through",
          "tag": "Enabler"
        },
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "69%",
          "share": 0.69
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+67%",
          "share": 0.67
        },
        {
          "label": "Mill decks that run it",
          "value": "71%",
          "share": 0.71
        }
      ]
    },
    {
      "name": "Thieves' Guild Enforcer",
      "manaCost": "{B}",
      "mv": 1,
      "typeLine": "Creature — Human Rogue",
      "type": "Creature",
      "text": "Flash\nWhenever this creature or another Rogue you control enters, each opponent mills two cards.\nAs long as an opponent has eight or more cards in their graveyard, this creature gets +2/+1 and has deathtouch.",
      "pt": "1/1",
      "price": 0.33,
      "qty": 1,
      "job": "Theme",
      "why": "More mill on top of Anowon's trigger. In 67% of Bracket-2 decks; EDHREC synergy +0.73; 77% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/d/f/df99f770-2c39-4025-a8a2-a5890f61eb53.jpg?1783930698",
      "reasons": [
        {
          "text": "More mill on top of Anowon's trigger",
          "tag": "Payoff"
        },
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "67%",
          "share": 0.67
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+73%",
          "share": 0.73
        },
        {
          "label": "Mill decks that run it",
          "value": "77%",
          "share": 0.77
        }
      ]
    },
    {
      "name": "Invisible Stalker",
      "manaCost": "{1}{U}",
      "mv": 2,
      "typeLine": "Creature — Human Rogue",
      "type": "Creature",
      "text": "Hexproof (This creature can't be the target of spells or abilities your opponents control.)\nThis creature can't be blocked.",
      "pt": "1/1",
      "price": 1.19,
      "qty": 1,
      "job": "Theme",
      "why": "Evasive Rogue (can't be blocked), so it gets Anowon's trigger through. In 73% of Bracket-2 decks; EDHREC synergy +0.75; 76% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/1/4/14d265aa-c1d8-4faa-b282-5c273ab725fd.jpg?1783929486",
      "reasons": [
        {
          "text": "Evasive Rogue (can't be blocked), so it gets Anowon's trigger through",
          "tag": "Enabler"
        },
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "73%",
          "share": 0.73
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+75%",
          "share": 0.75
        },
        {
          "label": "Mill decks that run it",
          "value": "76%",
          "share": 0.76
        }
      ]
    },
    {
      "name": "Nighthawk Scavenger",
      "manaCost": "{1}{B}{B}",
      "mv": 3,
      "typeLine": "Creature — Vampire Rogue",
      "type": "Creature",
      "text": "Flying, deathtouch, lifelink\nNighthawk Scavenger's power is equal to 1 plus the number of card types among cards in your opponents' graveyards.",
      "pt": "1+*/3",
      "price": 0.57,
      "qty": 1,
      "job": "Theme",
      "why": "Evasive Rogue (flying), so it gets Anowon's trigger through. In 57% of Bracket-2 decks; EDHREC synergy +0.61; 65% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/4/7/47433ce9-1ac6-4359-a5e4-4ec68490cb0c.jpg?1783911927",
      "reasons": [
        {
          "text": "Evasive Rogue (flying), so it gets Anowon's trigger through",
          "tag": "Enabler"
        },
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "57%",
          "share": 0.57
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+61%",
          "share": 0.61
        },
        {
          "label": "Mill decks that run it",
          "value": "65%",
          "share": 0.65
        }
      ]
    },
    {
      "name": "Changeling Outcast",
      "manaCost": "{B}",
      "mv": 1,
      "typeLine": "Creature — Shapeshifter",
      "type": "Creature",
      "text": "Changeling (This card is every creature type.)\nThis creature can't block and can't be blocked.",
      "pt": "1/1",
      "price": 2.38,
      "qty": 1,
      "job": "Theme",
      "why": "Evasive Rogue (can't be blocked), so it gets Anowon's trigger through. In 67% of Bracket-2 decks; EDHREC synergy +0.55; 67% of mill-theme decks",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/a/b/ab499df5-ed76-43ad-81b3-70afd0487ccd.jpg?1783911932",
      "reasons": [
        {
          "text": "Evasive Rogue (can't be blocked), so it gets Anowon's trigger through",
          "tag": "Enabler"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "67%",
          "share": 0.67
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+55%",
          "share": 0.55
        },
        {
          "label": "Mill decks that run it",
          "value": "67%",
          "share": 0.67
        }
      ]
    },
    {
      "name": "Deathcult Rogue",
      "manaCost": "{1}{U/B}{U/B}",
      "mv": 3,
      "typeLine": "Creature — Human Rogue",
      "type": "Creature",
      "text": "This creature can't be blocked except by Rogues.",
      "pt": "2/2",
      "price": 0.16,
      "qty": 1,
      "job": "Theme",
      "why": "Evasive Rogue (can't be blocked), so it gets Anowon's trigger through; a hidden gem: 27x likelier in these decks than in others that could run it, yet only 11% play it; a fellow Rogue",
      "source": "spice",
      "image": "https://cards.scryfall.io/normal/front/a/4/a4c186d2-e631-4811-83ea-fdb54e730a5d.jpg?1783940095",
      "reasons": [
        {
          "text": "Evasive Rogue (can't be blocked), so it gets Anowon's trigger through",
          "tag": "Enabler"
        },
        {
          "text": "A hidden gem: 27x likelier in these decks than in others that could run it, yet only 11% play it",
          "tag": "Hidden gem"
        },
        {
          "text": "A fellow Rogue",
          "tag": "Tribe"
        }
      ],
      "stats": []
    },
    {
      "name": "Earwig Squad",
      "manaCost": "{3}{B}{B}",
      "mv": 5,
      "typeLine": "Creature — Goblin Rogue",
      "type": "Creature",
      "text": "Prowl {2}{B} (You may cast this for its prowl cost if you dealt combat damage to a player this turn with a Goblin or Rogue.)\nWhen this creature enters, if its prowl cost was paid, search target opponent's library for three cards and exile them. Then that player shuffles.",
      "pt": "5/3",
      "price": 0.46,
      "qty": 1,
      "job": "Theme",
      "why": "A hidden gem: 44x likelier in these decks than in others that could run it, yet only 7% play it; a fellow Rogue",
      "source": "spice",
      "image": "https://cards.scryfall.io/normal/front/c/1/c12759ab-97c7-406a-bf57-eec74839f8f6.jpg?1783939990",
      "reasons": [
        {
          "text": "A hidden gem: 44x likelier in these decks than in others that could run it, yet only 7% play it",
          "tag": "Hidden gem"
        },
        {
          "text": "A fellow Rogue",
          "tag": "Tribe"
        }
      ],
      "stats": []
    },
    {
      "name": "Faerie Vandal",
      "manaCost": "{1}{U}",
      "mv": 2,
      "typeLine": "Creature — Faerie Rogue",
      "type": "Creature",
      "text": "Flash (You may cast this spell any time you could cast an instant.)\nFlying\nWhenever you draw your second card each turn, put a +1/+1 counter on this creature.",
      "pt": "1/2",
      "price": 0.33,
      "qty": 1,
      "job": "Theme",
      "why": "Evasive Rogue (flying), so it gets Anowon's trigger through. In 51% of Bracket-2 decks; EDHREC synergy +0.53; 49% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/7/6/7645247b-e65a-4912-ac22-e6a0fa806dd7.jpg?1783923147",
      "reasons": [
        {
          "text": "Evasive Rogue (flying), so it gets Anowon's trigger through",
          "tag": "Enabler"
        },
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "51%",
          "share": 0.51
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+53%",
          "share": 0.53
        },
        {
          "label": "Mill decks that run it",
          "value": "49%",
          "share": 0.49
        }
      ]
    },
    {
      "name": "Marsh Flitter",
      "manaCost": "{3}{B}",
      "mv": 4,
      "typeLine": "Creature — Faerie Rogue",
      "type": "Creature",
      "text": "Flying\nWhen this creature enters, create two 1/1 black Goblin Rogue creature tokens.\nSacrifice a Goblin: This creature has base power and toughness 3/3 until end of turn.",
      "pt": "1/1",
      "price": 0.16,
      "qty": 1,
      "job": "Theme",
      "why": "Evasive Rogue (flying), so it gets Anowon's trigger through; a hidden gem: 50x likelier in these decks than in others that could run it, yet only 19% play it; from the same set as Anowon, so it shares its world and story; a fellow Rogue",
      "source": "spice",
      "image": "https://cards.scryfall.io/normal/front/6/4/64da2ec1-fca9-4488-8ac7-78d645a8bf62.jpg?1783929476",
      "reasons": [
        {
          "text": "Evasive Rogue (flying), so it gets Anowon's trigger through",
          "tag": "Enabler"
        },
        {
          "text": "A hidden gem: 50x likelier in these decks than in others that could run it, yet only 19% play it",
          "tag": "Hidden gem"
        },
        {
          "text": "From the same set as Anowon, so it shares its world and story",
          "tag": "Flavor"
        }
      ],
      "stats": []
    },
    {
      "name": "Mercurial Spelldancer",
      "manaCost": "{1}{U}",
      "mv": 2,
      "typeLine": "Creature — Phyrexian Rogue",
      "type": "Creature",
      "text": "This creature can't be blocked.\nWhenever you cast a noncreature spell, put an oil counter on this creature.\nWhenever this creature deals combat damage to a player, you may remove two oil counters from it. If you do, when you next cast an instant or sorcery spell this turn, copy that spell. You may choose new targets for the copy.",
      "pt": "2/1",
      "price": 0.41,
      "qty": 1,
      "job": "Theme",
      "why": "Evasive Rogue (can't be blocked), so it gets Anowon's trigger through",
      "source": "engine",
      "image": "https://cards.scryfall.io/normal/front/c/f/cf28c75d-1fb3-44cc-b651-5b2830e22add.jpg?1783918060",
      "reasons": [
        {
          "text": "Evasive Rogue (can't be blocked), so it gets Anowon's trigger through",
          "tag": "Enabler"
        }
      ],
      "stats": []
    },
    {
      "name": "Thieving Skydiver",
      "manaCost": "{1}{U}",
      "mv": 2,
      "typeLine": "Creature — Merfolk Rogue",
      "type": "Creature",
      "text": "Kicker {X}. X can't be 0. (You may pay an additional {X} as you cast this spell.)\nFlying\nWhen this creature enters, if it was kicked, gain control of target artifact with mana value X or less. If that artifact is an Equipment, attach it to this creature.",
      "pt": "2/1",
      "price": 0.39,
      "qty": 1,
      "job": "Theme",
      "why": "Evasive Rogue (flying), so it gets Anowon's trigger through. In 51% of Bracket-2 decks; EDHREC synergy +0.50; 50% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/0/6/06996ff1-7f57-4e73-940a-a58c4482cadd.jpg?1783911936",
      "reasons": [
        {
          "text": "Evasive Rogue (flying), so it gets Anowon's trigger through",
          "tag": "Enabler"
        },
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "51%",
          "share": 0.51
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+50%",
          "share": 0.5
        },
        {
          "label": "Mill decks that run it",
          "value": "50%",
          "share": 0.5
        }
      ]
    },
    {
      "name": "Blackblade Reforged",
      "manaCost": "{2}",
      "mv": 2,
      "typeLine": "Legendary Artifact — Equipment",
      "type": "Artifact",
      "text": "Equipped creature gets +1/+1 for each land you control.\nEquip legendary creature {3}\nEquip {7}",
      "pt": null,
      "price": 3.34,
      "qty": 1,
      "job": "Theme",
      "why": "Grows with your lands: with 10 lands that's +10 damage, and the mill grows with it; Equips to Anowon (legendary) for just 3",
      "source": "engine",
      "image": "https://cards.scryfall.io/normal/front/2/4/240448cd-c308-49ae-9e4b-0c35adc59fba.jpg?1783921401",
      "reasons": [
        {
          "text": "Grows with your lands: with 10 lands that's +10 damage, and the mill grows with it",
          "tag": "Amplifier"
        },
        {
          "text": "Equips to Anowon (legendary) for just 3",
          "tag": "Commander fit"
        }
      ],
      "stats": []
    },
    {
      "name": "Whispersteel Dagger",
      "manaCost": "{2}{B}",
      "mv": 3,
      "typeLine": "Artifact — Equipment",
      "type": "Artifact",
      "text": "Equipped creature gets +2/+0.\nWhenever equipped creature deals combat damage to a player, you may cast a creature spell from that player's graveyard this turn, and you may spend mana as though it were mana of any color to cast that spell.\nEquip {3}",
      "pt": null,
      "price": 0.31,
      "qty": 1,
      "job": "Theme",
      "why": "Makes the hit bigger, so the mill grows with it; Turns the cards Anowon mills into your resources",
      "source": "engine",
      "image": "https://cards.scryfall.io/normal/front/2/b/2bcf89c2-32cc-4c26-8fe4-8cf54f5a2675.jpg?1783929493",
      "reasons": [
        {
          "text": "Makes the hit bigger, so the mill grows with it",
          "tag": "Amplifier"
        },
        {
          "text": "Turns the cards Anowon mills into your resources",
          "tag": "Payoff"
        }
      ],
      "stats": []
    },
    {
      "name": "Cloak and Dagger",
      "manaCost": "{2}",
      "mv": 2,
      "typeLine": "Kindred Artifact — Rogue Equipment",
      "type": "Artifact",
      "text": "Equipped creature gets +2/+0 and has shroud. (It can't be the target of spells or abilities.)\nWhenever a Rogue creature enters, you may attach this Equipment to it.\nEquip {3}",
      "pt": null,
      "price": 1.19,
      "qty": 1,
      "job": "Theme",
      "why": "Makes the hit bigger, so the mill grows with it",
      "source": "engine",
      "image": "https://cards.scryfall.io/normal/front/3/8/38bb3e3c-1a7d-4bc4-b69d-6a8e9f1b3fe7.jpg?1783942775",
      "reasons": [
        {
          "text": "Makes the hit bigger, so the mill grows with it",
          "tag": "Amplifier"
        }
      ],
      "stats": []
    },
    {
      "name": "Butch DeLoria, Tunnel Snake",
      "manaCost": "{1}{B}",
      "mv": 2,
      "typeLine": "Legendary Creature — Human Rogue",
      "type": "Creature",
      "text": "Menace (This creature can't be blocked except by two or more creatures.)\nTunnel Snakes Rule! — Whenever Butch DeLoria attacks, it gets +1/+1 until end of turn for each other Rogue and/or Snake you control.\n{1}{B}: Put a menace counter on another target creature. It becomes a Rogue in addition to its other types.",
      "pt": "2/2",
      "price": 0.31,
      "qty": 1,
      "job": "Theme",
      "why": "Evasive Rogue (menace), so it gets Anowon's trigger through",
      "source": "engine",
      "image": "https://cards.scryfall.io/normal/front/d/6/d6ed508c-ff2c-444c-8149-34b29e2fbebe.jpg?1783912408",
      "reasons": [
        {
          "text": "Evasive Rogue (menace), so it gets Anowon's trigger through",
          "tag": "Enabler"
        }
      ],
      "stats": []
    },
    {
      "name": "Scytheclaw",
      "manaCost": "{5}",
      "mv": 5,
      "typeLine": "Artifact — Equipment",
      "type": "Artifact",
      "text": "Living weapon (When this Equipment enters, create a 0/0 black Phyrexian Germ creature token, then attach this to it.)\nEquipped creature gets +1/+1.\nWhenever equipped creature deals combat damage to a player, that player loses half their life, rounded up.\nEquip {3}",
      "pt": null,
      "price": 0.34,
      "qty": 1,
      "job": "Theme",
      "why": "Makes the hit bigger, so the mill grows with it; A second clock: life loss isn't damage, so it adds no mill, but it races their life total while Anowon races their library",
      "source": "engine",
      "image": "https://cards.scryfall.io/normal/front/a/1/a1fc07f5-170f-43a1-9f65-a3f702655226.jpg?1783915591",
      "reasons": [
        {
          "text": "Makes the hit bigger, so the mill grows with it",
          "tag": "Amplifier"
        },
        {
          "text": "A second clock: life loss isn't damage, so it adds no mill, but it races their life total while Anowon races their library",
          "tag": "Second clock"
        }
      ],
      "stats": []
    },
    {
      "name": "Bonehoard",
      "manaCost": "{4}",
      "mv": 4,
      "typeLine": "Artifact — Equipment",
      "type": "Artifact",
      "text": "Living weapon (When this Equipment enters, create a 0/0 black Phyrexian Germ creature token, then attach this to it.)\nEquipped creature gets +X/+X, where X is the number of creature cards in all graveyards.\nEquip {2}",
      "pt": null,
      "price": 0.92,
      "qty": 1,
      "job": "Theme",
      "why": "Makes the hit bigger, so the mill grows with it; Turns the cards Anowon mills into your resources",
      "source": "engine",
      "image": "https://cards.scryfall.io/normal/front/5/7/57c0258f-f464-4f52-b234-ba44a76d932a.jpg?1783923942",
      "reasons": [
        {
          "text": "Makes the hit bigger, so the mill grows with it",
          "tag": "Amplifier"
        },
        {
          "text": "Turns the cards Anowon mills into your resources",
          "tag": "Payoff"
        }
      ],
      "stats": []
    },
    {
      "name": "Shadow Stinger",
      "manaCost": "{2}{B}",
      "mv": 3,
      "typeLine": "Creature — Vampire Rogue",
      "type": "Creature",
      "text": "Tap another untapped Rogue you control: This creature gains deathtouch until end of turn.\nWhenever this creature deals combat damage to a player, that player mills three cards. (They put the top three cards of their library into their graveyard.)",
      "pt": "1/4",
      "price": 0.14,
      "qty": 1,
      "job": "Theme",
      "why": "More mill on top of Anowon's trigger; a hidden gem: 44x likelier in these decks than in others that could run it, yet only 8% play it; a fellow Rogue/Vampire",
      "source": "spice",
      "image": "https://cards.scryfall.io/normal/front/0/9/093e0b1e-2cd9-4743-9c0e-b8f3fbc41798.jpg?1783929367",
      "reasons": [
        {
          "text": "More mill on top of Anowon's trigger",
          "tag": "Payoff"
        },
        {
          "text": "A hidden gem: 44x likelier in these decks than in others that could run it, yet only 8% play it",
          "tag": "Hidden gem"
        },
        {
          "text": "A fellow Rogue/Vampire",
          "tag": "Tribe"
        }
      ],
      "stats": []
    },
    {
      "name": "Varragoth, Bloodsky Sire",
      "manaCost": "{2}{B}",
      "mv": 3,
      "typeLine": "Legendary Creature — Demon Rogue",
      "type": "Creature",
      "text": "Deathtouch\nBoast — {1}{B}: Target player searches their library for a card, then shuffles and puts that card on top. (Activate only if this creature attacked this turn and only once each turn.)",
      "pt": "2/3",
      "price": 4.97,
      "qty": 1,
      "job": "Theme",
      "why": "in 26% of Bracket-2 decks; EDHREC synergy +0.34; 39% of mill-theme decks; text matches commander's mechanics",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/e/f/efa8dbf0-4e5a-452b-826f-5813e8cd9d85.jpg?1783928237",
      "reasons": [
        {
          "text": "Its text matches what the commander does",
          "tag": "Primer tip"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "26%",
          "share": 0.26
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+34%",
          "share": 0.34
        },
        {
          "label": "Mill decks that run it",
          "value": "39%",
          "share": 0.39
        }
      ]
    },
    {
      "name": "Rogue's Passage",
      "manaCost": "",
      "mv": 0,
      "typeLine": "Land",
      "type": "Land",
      "text": "{T}: Add {C}.\n{4}, {T}: Target creature can't be blocked this turn.",
      "pt": null,
      "price": 0.77,
      "qty": 1,
      "job": "Lands",
      "why": "in 65% of Bracket-2 decks; EDHREC synergy +0.45; 70% of mill-theme decks",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/4/4/4493b62b-f354-47ff-9dcf-cc6e29de77c6.jpg?1785497634",
      "reasons": [],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "65%",
          "share": 0.65
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+45%",
          "share": 0.45
        },
        {
          "label": "Mill decks that run it",
          "value": "70%",
          "share": 0.7
        }
      ]
    },
    {
      "name": "Drowned Catacomb",
      "manaCost": "",
      "mv": 0,
      "typeLine": "Land",
      "type": "Land",
      "text": "This land enters tapped unless you control an Island or a Swamp.\n{T}: Add {U} or {B}.",
      "pt": null,
      "price": 0.41,
      "qty": 1,
      "job": "Lands",
      "why": "in 41% of Bracket-2 decks; 50% of mill-theme decks; WotC staple: in 44% of modern precons",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/4/a/4acb0f92-74be-40e8-b70e-61c4aaaeb47b.jpg?1789599912",
      "reasons": [
        {
          "text": "A Wizards staple",
          "tag": "Staple"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "41%",
          "share": 0.41
        },
        {
          "label": "Mill decks that run it",
          "value": "50%",
          "share": 0.5
        },
        {
          "label": "Modern Wizards precons that run it",
          "value": "44%",
          "share": 0.44
        }
      ]
    },
    {
      "name": "Dimir Aqueduct",
      "manaCost": "",
      "mv": 0,
      "typeLine": "Land",
      "type": "Land",
      "text": "This land enters tapped.\nWhen this land enters, return a land you control to its owner's hand.\n{T}: Add {U}{B}.",
      "pt": null,
      "price": 0.37,
      "qty": 1,
      "job": "Lands",
      "why": "in 54% of Bracket-2 decks; EDHREC synergy +0.19; 51% of mill-theme decks",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/8/4/84bf9d60-64b8-4209-acfe-e07eefc6bf1f.jpg?1783909578",
      "reasons": [],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "54%",
          "share": 0.54
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+19%",
          "share": 0.19
        },
        {
          "label": "Mill decks that run it",
          "value": "51%",
          "share": 0.51
        }
      ]
    },
    {
      "name": "Choked Estuary",
      "manaCost": "",
      "mv": 0,
      "typeLine": "Land",
      "type": "Land",
      "text": "As this land enters, you may reveal an Island or Swamp card from your hand. If you don't, this land enters tapped.\n{T}: Add {U} or {B}.",
      "pt": null,
      "price": 0.35,
      "qty": 1,
      "job": "Lands",
      "why": "in 37% of Bracket-2 decks; 39% of mill-theme decks; WotC staple: in 44% of modern precons",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/0/c/0c37e84e-e7e0-4dfe-bf17-daeb2e434861.jpg?1783903208",
      "reasons": [
        {
          "text": "A Wizards staple",
          "tag": "Staple"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "37%",
          "share": 0.37
        },
        {
          "label": "Mill decks that run it",
          "value": "39%",
          "share": 0.39
        },
        {
          "label": "Modern Wizards precons that run it",
          "value": "44%",
          "share": 0.44
        }
      ]
    },
    {
      "name": "Darkwater Catacombs",
      "manaCost": "",
      "mv": 0,
      "typeLine": "Land",
      "type": "Land",
      "text": "{1}, {T}: Add {U}{B}.",
      "pt": null,
      "price": 0.33,
      "qty": 1,
      "job": "Lands",
      "why": "in 37% of Bracket-2 decks; 37% of mill-theme decks; WotC staple: in 38% of modern precons",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/0/3/03fbf51d-f622-4629-a228-a03ce7caf500.jpg?1783906991",
      "reasons": [
        {
          "text": "A Wizards staple",
          "tag": "Staple"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "37%",
          "share": 0.37
        },
        {
          "label": "Mill decks that run it",
          "value": "37%",
          "share": 0.37
        },
        {
          "label": "Modern Wizards precons that run it",
          "value": "38%",
          "share": 0.38
        }
      ]
    },
    {
      "name": "Bojuka Bog",
      "manaCost": "",
      "mv": 0,
      "typeLine": "Land",
      "type": "Land",
      "text": "This land enters tapped.\nWhen this land enters, exile target player's graveyard.\n{T}: Add {B}.",
      "pt": null,
      "price": 1.43,
      "qty": 1,
      "job": "Lands",
      "why": "in 34% of Bracket-2 decks; 37% of mill-theme decks; WotC staple: in 41% of modern precons",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/5/5/55b5b094-9d2d-4d96-b90c-78fecdae725a.jpg?1783903734",
      "reasons": [
        {
          "text": "A Wizards staple",
          "tag": "Staple"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "34%",
          "share": 0.34
        },
        {
          "label": "Mill decks that run it",
          "value": "37%",
          "share": 0.37
        },
        {
          "label": "Modern Wizards precons that run it",
          "value": "41%",
          "share": 0.41
        }
      ]
    },
    {
      "name": "Underground River",
      "manaCost": "",
      "mv": 0,
      "typeLine": "Land",
      "type": "Land",
      "text": "{T}: Add {C}.\n{T}: Add {U} or {B}. This land deals 1 damage to you.",
      "pt": null,
      "price": 0.54,
      "qty": 1,
      "job": "Lands",
      "why": "in 29% of Bracket-2 decks; 37% of mill-theme decks; WotC staple: in 38% of modern precons",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/e/8/e8b05f37-815f-4854-bf82-ca544ca67532.jpg?1789599935",
      "reasons": [
        {
          "text": "A Wizards staple",
          "tag": "Staple"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "29%",
          "share": 0.29
        },
        {
          "label": "Mill decks that run it",
          "value": "37%",
          "share": 0.37
        },
        {
          "label": "Modern Wizards precons that run it",
          "value": "38%",
          "share": 0.38
        }
      ]
    },
    {
      "name": "Temple of Deceit",
      "manaCost": "",
      "mv": 0,
      "typeLine": "Land",
      "type": "Land",
      "text": "This land enters tapped.\nWhen this land enters, scry 1. (Look at the top card of your library. You may put that card on the bottom.)\n{T}: Add {U} or {B}.",
      "pt": null,
      "price": 0.19,
      "qty": 1,
      "job": "Lands",
      "why": "in 30% of Bracket-2 decks; 28% of mill-theme decks; WotC staple: in 38% of modern precons",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/e/1/e18748ce-e52e-4cd1-89d4-cd2578a0d574.jpg?1783908897",
      "reasons": [
        {
          "text": "A Wizards staple",
          "tag": "Staple"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "30%",
          "share": 0.3
        },
        {
          "label": "Mill decks that run it",
          "value": "28%",
          "share": 0.28
        },
        {
          "label": "Modern Wizards precons that run it",
          "value": "38%",
          "share": 0.38
        }
      ]
    },
    {
      "name": "Reliquary Tower",
      "manaCost": "",
      "mv": 0,
      "typeLine": "Land",
      "type": "Land",
      "text": "You have no maximum hand size.\n{T}: Add {C}.",
      "pt": null,
      "price": 5.08,
      "qty": 1,
      "job": "Lands",
      "why": "in 32% of Bracket-2 decks; 45% of mill-theme decks",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/e/2/e2a27742-08c1-4153-af7f-25a7a98f585e.jpg?1783903721",
      "reasons": [],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "32%",
          "share": 0.32
        },
        {
          "label": "Mill decks that run it",
          "value": "45%",
          "share": 0.45
        }
      ]
    },
    {
      "name": "Tainted Isle",
      "manaCost": "",
      "mv": 0,
      "typeLine": "Land",
      "type": "Land",
      "text": "{T}: Add {C}.\n{T}: Add {U} or {B}. Activate only if you control a Swamp.",
      "pt": null,
      "price": 2.08,
      "qty": 1,
      "job": "Lands",
      "why": "in 31% of Bracket-2 decks; 31% of mill-theme decks",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/7/0/70e8e7e2-e9ea-4358-805e-c5110c8d8443.jpg?1783909566",
      "reasons": [],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "31%",
          "share": 0.31
        },
        {
          "label": "Mill decks that run it",
          "value": "31%",
          "share": 0.31
        }
      ]
    },
    {
      "name": "Terramorphic Expanse",
      "manaCost": "",
      "mv": 0,
      "typeLine": "Land",
      "type": "Land",
      "text": "{T}, Sacrifice this land: Search your library for a basic land card, put it onto the battlefield tapped, then shuffle.",
      "pt": null,
      "price": 0.32,
      "qty": 1,
      "job": "Lands",
      "why": "in 8% of Bracket-2 decks; 8% of mill-theme decks; WotC staple: in 49% of modern precons",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/a/8/a81f924b-0527-4311-8120-9bfff71524f6.jpg?1783903191",
      "reasons": [
        {
          "text": "A Wizards staple",
          "tag": "Staple"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "8%",
          "share": 0.08
        },
        {
          "label": "Mill decks that run it",
          "value": "8%",
          "share": 0.08
        },
        {
          "label": "Modern Wizards precons that run it",
          "value": "49%",
          "share": 0.49
        }
      ]
    },
    {
      "name": "Fetid Pools",
      "manaCost": "",
      "mv": 0,
      "typeLine": "Land — Island Swamp",
      "type": "Land",
      "text": "({T}: Add {U} or {B}.)\nThis land enters tapped.\nCycling {2} ({2}, Discard this card: Draw a card.)",
      "pt": null,
      "price": 0.29,
      "qty": 1,
      "job": "Lands",
      "why": "in 15% of Bracket-2 decks; 13% of mill-theme decks; WotC staple: in 38% of modern precons",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/5/f/5fa4556f-2fdc-42e6-98cb-291cee2ca3ac.jpg?1783903202",
      "reasons": [
        {
          "text": "A Wizards staple",
          "tag": "Staple"
        }
      ],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "15%",
          "share": 0.15
        },
        {
          "label": "Mill decks that run it",
          "value": "13%",
          "share": 0.13
        },
        {
          "label": "Modern Wizards precons that run it",
          "value": "38%",
          "share": 0.38
        }
      ]
    },
    {
      "name": "Dismal Backwater",
      "manaCost": "",
      "mv": 0,
      "typeLine": "Land",
      "type": "Land",
      "text": "This land enters tapped.\nWhen this land enters, you gain 1 life.\n{T}: Add {U} or {B}.",
      "pt": null,
      "price": 0.16,
      "qty": 1,
      "job": "Lands",
      "why": "in 36% of Bracket-2 decks; EDHREC synergy +0.22; 29% of mill-theme decks",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/0/8/082b52c9-c46e-44d3-b723-546ba528e07b.jpg?1783907280",
      "reasons": [],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "36%",
          "share": 0.36
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+22%",
          "share": 0.22
        },
        {
          "label": "Mill decks that run it",
          "value": "29%",
          "share": 0.29
        }
      ]
    },
    {
      "name": "Jwar Isle Refuge",
      "manaCost": "",
      "mv": 0,
      "typeLine": "Land",
      "type": "Land",
      "text": "This land enters tapped.\nWhen this land enters, you gain 1 life.\n{T}: Add {U} or {B}.",
      "pt": null,
      "price": 0.4,
      "qty": 1,
      "job": "Lands",
      "why": "in 30% of Bracket-2 decks; EDHREC synergy +0.26; 24% of mill-theme decks",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/6/d/6d103181-25a1-4928-ac37-adf11038d5b5.jpg?1783929441",
      "reasons": [],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "30%",
          "share": 0.3
        },
        {
          "label": "More common with Anowon than elsewhere",
          "value": "+26%",
          "share": 0.26
        },
        {
          "label": "Mill decks that run it",
          "value": "24%",
          "share": 0.24
        }
      ]
    },
    {
      "name": "Shipwreck Marsh",
      "manaCost": "",
      "mv": 0,
      "typeLine": "Land",
      "type": "Land",
      "text": "This land enters tapped unless you control two or more other lands.\n{T}: Add {U} or {B}.",
      "pt": null,
      "price": 1.48,
      "qty": 1,
      "job": "Lands",
      "why": "in 31% of Bracket-2 decks; 43% of mill-theme decks",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/9/e/9e944c5b-68ac-4a30-bbd4-09a4288319ce.jpg?1788878245",
      "reasons": [],
      "stats": [
        {
          "label": "Bracket 2 decks that run it",
          "value": "31%",
          "share": 0.31
        },
        {
          "label": "Mill decks that run it",
          "value": "43%",
          "share": 0.43
        }
      ]
    },
    {
      "name": "Island",
      "manaCost": "",
      "mv": 0,
      "typeLine": "Basic Land — Island",
      "type": "Land",
      "text": "({T}: Add {U}.)",
      "pt": null,
      "price": null,
      "qty": 10,
      "job": "Lands",
      "why": "basic land, split by color requirements",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/1/3/1335d293-3dd2-4f13-bd2c-22181f4528ee.jpg?1791578424",
      "reasons": [
        {
          "text": "Basic land, split by color requirements",
          "tag": "Mana base"
        }
      ],
      "stats": []
    },
    {
      "name": "Swamp",
      "manaCost": "",
      "mv": 0,
      "typeLine": "Basic Land — Swamp",
      "type": "Land",
      "text": "({T}: Add {B}.)",
      "pt": null,
      "price": null,
      "qty": 8,
      "job": "Lands",
      "why": "basic land, split by color requirements",
      "source": "proven",
      "image": "https://cards.scryfall.io/normal/front/b/2/b233b117-9369-45c1-80c5-cc857386b6be.jpg?1791578437",
      "reasons": [
        {
          "text": "Basic land, split by color requirements",
          "tag": "Mana base"
        }
      ],
      "stats": []
    }
  ],
  "swaps": {
    "Lands": [
      {
        "name": "Myriad Landscape",
        "manaCost": "",
        "mv": 0,
        "typeLine": "Land",
        "type": "Land",
        "text": "This land enters tapped.\n{T}: Add {C}.\n{2}, {T}, Sacrifice this land: Search your library for up to two basic land cards that share a land type, put them onto the battlefield tapped, then shuffle.",
        "pt": null,
        "price": 0.31,
        "job": "Lands",
        "image": "https://cards.scryfall.io/normal/front/a/0/a0e2098f-1d94-491a-a7e9-a45a9f69e3a8.jpg?1783906009"
      },
      {
        "name": "Polluted Delta",
        "manaCost": "",
        "mv": 0,
        "typeLine": "Land",
        "type": "Land",
        "text": "{T}, Pay 1 life, Sacrifice this land: Search your library for an Island or Swamp card, put it onto the battlefield, then shuffle.",
        "pt": null,
        "price": 18.59,
        "job": "Lands",
        "image": "https://cards.scryfall.io/normal/front/6/e/6e288374-2b71-4ace-b1d2-a19fee6cb4af.jpg?1783911240"
      },
      {
        "name": "Flooded Strand",
        "manaCost": "",
        "mv": 0,
        "typeLine": "Land",
        "type": "Land",
        "text": "{T}, Pay 1 life, Sacrifice this land: Search your library for a Plains or Island card, put it onto the battlefield, then shuffle.",
        "pt": null,
        "price": 14.22,
        "job": "Lands",
        "image": "https://cards.scryfall.io/normal/front/8/f/8f85e12c-196b-4459-b81f-0c9c854e9f57.jpg?1783911240"
      },
      {
        "name": "Bloodstained Mire",
        "manaCost": "",
        "mv": 0,
        "typeLine": "Land",
        "type": "Land",
        "text": "{T}, Pay 1 life, Sacrifice this land: Search your library for a Swamp or Mountain card, put it onto the battlefield, then shuffle.",
        "pt": null,
        "price": 18.3,
        "job": "Lands",
        "image": "https://cards.scryfall.io/normal/front/5/7/579743fe-f71e-4cb2-8629-d6b02ed1591d.jpg?1783911241"
      },
      {
        "name": "Fabled Passage",
        "manaCost": "",
        "mv": 0,
        "typeLine": "Land",
        "type": "Land",
        "text": "{T}, Sacrifice this land: Search your library for a basic land card, put it onto the battlefield tapped, then shuffle. Then if you control four or more lands, untap that land.",
        "pt": null,
        "price": 0.83,
        "job": "Lands",
        "image": "https://cards.scryfall.io/normal/front/7/6/76edd22f-808e-4a7c-b941-13c0f5e30418.jpg?1789599905"
      }
    ],
    "Ramp": [
      {
        "name": "Lightning Greaves",
        "manaCost": "{2}",
        "mv": 2,
        "typeLine": "Artifact — Equipment",
        "type": "Artifact",
        "text": "Equipped creature has haste and shroud. (It can't be the target of spells or abilities.)\nEquip {0}",
        "pt": null,
        "price": 3.8,
        "job": "Ramp",
        "image": "https://cards.scryfall.io/normal/front/b/6/b61634ae-05be-4b56-8ebb-9d4ade902e42.jpg?1783903217"
      },
      {
        "name": "Skullclamp",
        "manaCost": "{1}",
        "mv": 1,
        "typeLine": "Artifact — Equipment",
        "type": "Artifact",
        "text": "Equipped creature gets +1/-1.\nWhenever equipped creature dies, draw two cards.\nEquip {1}",
        "pt": null,
        "price": 5.04,
        "job": "Ramp",
        "image": "https://cards.scryfall.io/normal/front/1/d/1d8b007b-3169-4ee3-80c7-781fc096fc7a.jpg?1783903215"
      },
      {
        "name": "Wayfarer's Bauble",
        "manaCost": "{1}",
        "mv": 1,
        "typeLine": "Artifact",
        "type": "Artifact",
        "text": "{2}, {T}, Sacrifice this artifact: Search your library for a basic land card, put that card onto the battlefield tapped, then shuffle.",
        "pt": null,
        "price": 5.79,
        "job": "Ramp",
        "image": "https://cards.scryfall.io/normal/front/b/2/b279f268-c37e-4a2d-8195-74f4881226fc.jpg?1785497631"
      },
      {
        "name": "Ashnod's Altar",
        "manaCost": "{3}",
        "mv": 3,
        "typeLine": "Artifact",
        "type": "Artifact",
        "text": "Sacrifice a creature: Add {C}{C}.",
        "pt": null,
        "price": 15.4,
        "job": "Ramp",
        "image": "https://cards.scryfall.io/normal/front/3/c/3c0f7157-a375-499c-92c7-d47d2e95dbad.jpg?1783915605"
      },
      {
        "name": "Herald's Horn",
        "manaCost": "{3}",
        "mv": 3,
        "typeLine": "Artifact",
        "type": "Artifact",
        "text": "As this artifact enters, choose a creature type.\nCreature spells you cast of the chosen type cost {1} less to cast.\nAt the beginning of your upkeep, look at the top card of your library. If it's a creature card of the chosen type, you may reveal it and put it into your hand.",
        "pt": null,
        "price": 5.37,
        "job": "Ramp",
        "image": "https://cards.scryfall.io/normal/front/4/b/4bfa71d4-4125-4404-9c24-979401bae592.jpg?1783913840"
      }
    ],
    "Card draw": [
      {
        "name": "Skullclamp",
        "manaCost": "{1}",
        "mv": 1,
        "typeLine": "Artifact — Equipment",
        "type": "Artifact",
        "text": "Equipped creature gets +1/-1.\nWhenever equipped creature dies, draw two cards.\nEquip {1}",
        "pt": null,
        "price": 5.04,
        "job": "Card draw",
        "image": "https://cards.scryfall.io/normal/front/1/d/1d8b007b-3169-4ee3-80c7-781fc096fc7a.jpg?1783903215"
      },
      {
        "name": "Solemn Simulacrum",
        "manaCost": "{4}",
        "mv": 4,
        "typeLine": "Artifact Creature — Golem",
        "type": "Creature",
        "text": "When this creature enters, you may search your library for a basic land card, put that card onto the battlefield tapped, then shuffle.\nWhen this creature dies, you may draw a card.",
        "pt": "2/2",
        "price": 0.3,
        "job": "Card draw",
        "image": "https://cards.scryfall.io/normal/front/d/a/daafd816-f7c1-4630-9e5c-a1e5db570a35.jpg?1783903212"
      },
      {
        "name": "Arcane Denial",
        "manaCost": "{1}{U}",
        "mv": 2,
        "typeLine": "Instant",
        "type": "Instant",
        "text": "Counter target spell. Its controller may draw up to two cards at the beginning of the next turn's upkeep.\nYou draw a card at the beginning of the next turn's upkeep.",
        "pt": null,
        "price": 1.86,
        "job": "Card draw",
        "image": "https://cards.scryfall.io/normal/front/5/e/5eb843ef-b223-40d0-a461-54b16d188d0e.jpg?1783903242"
      },
      {
        "name": "Brainstorm",
        "manaCost": "{U}",
        "mv": 1,
        "typeLine": "Instant",
        "type": "Instant",
        "text": "Draw three cards, then put two cards from your hand on top of your library in any order.",
        "pt": null,
        "price": 0.54,
        "job": "Card draw",
        "image": "https://cards.scryfall.io/normal/front/e/c/ec7d6864-7b6b-4f74-8474-9b9ec96b1d33.jpg?1789599806"
      },
      {
        "name": "Frantic Search",
        "manaCost": "{2}{U}",
        "mv": 3,
        "typeLine": "Instant",
        "type": "Instant",
        "text": "Draw two cards, then discard two cards. Untap up to three lands.",
        "pt": null,
        "price": 1.85,
        "job": "Card draw",
        "image": "https://cards.scryfall.io/normal/front/d/8/d8c5e52d-57ae-464b-8860-7dd39ebfef64.jpg?1783904806"
      }
    ],
    "Removal": [
      {
        "name": "Arcane Denial",
        "manaCost": "{1}{U}",
        "mv": 2,
        "typeLine": "Instant",
        "type": "Instant",
        "text": "Counter target spell. Its controller may draw up to two cards at the beginning of the next turn's upkeep.\nYou draw a card at the beginning of the next turn's upkeep.",
        "pt": null,
        "price": 1.86,
        "job": "Removal",
        "image": "https://cards.scryfall.io/normal/front/5/e/5eb843ef-b223-40d0-a461-54b16d188d0e.jpg?1783903242"
      },
      {
        "name": "Pongify",
        "manaCost": "{U}",
        "mv": 1,
        "typeLine": "Instant",
        "type": "Instant",
        "text": "Destroy target creature. It can't be regenerated. Its controller creates a 3/3 green Ape creature token.",
        "pt": null,
        "price": 3.12,
        "job": "Removal",
        "image": "https://cards.scryfall.io/normal/front/4/1/4131fa63-5afc-4b63-a4b4-f47b4bced87f.jpg?1783907100"
      },
      {
        "name": "Rapid Hybridization",
        "manaCost": "{U}",
        "mv": 1,
        "typeLine": "Instant",
        "type": "Instant",
        "text": "Destroy target creature. It can't be regenerated. That creature's controller creates a 3/3 green Frog Lizard creature token.",
        "pt": null,
        "price": 0.83,
        "job": "Removal",
        "image": "https://cards.scryfall.io/normal/front/c/c/ccda5bda-5afd-4548-bd48-12c780bfa68b.jpg?1783903791"
      },
      {
        "name": "Infernal Grasp",
        "manaCost": "{1}{B}",
        "mv": 2,
        "typeLine": "Instant",
        "type": "Instant",
        "text": "Destroy target creature. You lose 2 life.",
        "pt": null,
        "price": 0.36,
        "job": "Removal",
        "image": "https://cards.scryfall.io/normal/front/f/6/f67b323d-0dda-45f8-84b7-d883ce5045a8.jpg?1783903785"
      },
      {
        "name": "Withering Torment",
        "manaCost": "{2}{B}",
        "mv": 3,
        "typeLine": "Instant",
        "type": "Instant",
        "text": "Destroy target creature or enchantment. You lose 2 life.",
        "pt": null,
        "price": 1.54,
        "job": "Removal",
        "image": "https://cards.scryfall.io/normal/front/0/6/06d44ada-f98e-405f-89d3-ac1002bfb854.jpg?1783903235"
      }
    ],
    "Board wipes": [
      {
        "name": "Toxic Deluge",
        "manaCost": "{2}{B}",
        "mv": 3,
        "typeLine": "Sorcery",
        "type": "Sorcery",
        "text": "As an additional cost to cast this spell, pay X life.\nAll creatures get -X/-X until end of turn.",
        "pt": null,
        "price": 4.95,
        "job": "Board wipes",
        "image": "https://cards.scryfall.io/normal/front/d/e/de5afccc-8d42-4bd6-b068-b9ea2361655e.jpg?1783903236"
      },
      {
        "name": "Damnation",
        "manaCost": "{2}{B}{B}",
        "mv": 4,
        "typeLine": "Sorcery",
        "type": "Sorcery",
        "text": "Destroy all creatures. They can't be regenerated.",
        "pt": null,
        "price": 21.32,
        "job": "Board wipes",
        "image": "https://cards.scryfall.io/normal/front/d/3/d3c0aac5-b9f1-4446-bfea-3e1dd1cf1f2f.jpg?1783921909"
      },
      {
        "name": "Kindred Dominance",
        "manaCost": "{5}{B}{B}",
        "mv": 7,
        "typeLine": "Sorcery",
        "type": "Sorcery",
        "text": "Choose a creature type. Destroy all creatures that aren't of the chosen type.",
        "pt": null,
        "price": 4.4,
        "job": "Board wipes",
        "image": "https://cards.scryfall.io/normal/front/f/6/f6cd7c08-f5d4-4bdc-a254-809d900b0fc3.jpg?1783903243"
      },
      {
        "name": "Raise the Palisade",
        "manaCost": "{4}{U}",
        "mv": 5,
        "typeLine": "Sorcery",
        "type": "Sorcery",
        "text": "Choose a creature type. Return all creatures that aren't of the chosen type to their owners' hands.",
        "pt": null,
        "price": 12.14,
        "job": "Board wipes",
        "image": "https://cards.scryfall.io/normal/front/7/9/7966eb7a-0ef7-470f-9769-0d5f45f0395b.jpg?1783916033"
      },
      {
        "name": "Decree of Pain",
        "manaCost": "{6}{B}{B}",
        "mv": 8,
        "typeLine": "Sorcery",
        "type": "Sorcery",
        "text": "Destroy all creatures. They can't be regenerated. Draw a card for each creature destroyed this way.\nCycling {3}{B}{B} ({3}{B}{B}, Discard this card: Draw a card.)\nWhen you cycle this card, all creatures get -2/-2 until end of turn.",
        "pt": null,
        "price": 0.37,
        "job": "Board wipes",
        "image": "https://cards.scryfall.io/normal/front/b/d/bd594aeb-f5cc-4435-8ea8-c35c5824b58c.jpg?1783909622"
      }
    ],
    "Protection": [
      {
        "name": "Lightning Greaves",
        "manaCost": "{2}",
        "mv": 2,
        "typeLine": "Artifact — Equipment",
        "type": "Artifact",
        "text": "Equipped creature has haste and shroud. (It can't be the target of spells or abilities.)\nEquip {0}",
        "pt": null,
        "price": 3.8,
        "job": "Protection",
        "image": "https://cards.scryfall.io/normal/front/b/6/b61634ae-05be-4b56-8ebb-9d4ade902e42.jpg?1783903217"
      },
      {
        "name": "Whispersilk Cloak",
        "manaCost": "{3}",
        "mv": 3,
        "typeLine": "Artifact — Equipment",
        "type": "Artifact",
        "text": "Equipped creature can't be blocked and has shroud. (It can't be the target of spells or abilities.)\nEquip {2}",
        "pt": null,
        "price": 2.14,
        "job": "Protection",
        "image": "https://cards.scryfall.io/normal/front/a/3/a3f31ac4-09ca-4712-a311-50d28824bfad.jpg?1783903208"
      },
      {
        "name": "Champion's Helm",
        "manaCost": "{3}",
        "mv": 3,
        "typeLine": "Artifact — Equipment",
        "type": "Artifact",
        "text": "Equipped creature gets +2/+2.\nAs long as equipped creature is legendary, it has hexproof. (It can't be the target of spells or abilities your opponents control.)\nEquip {1}",
        "pt": null,
        "price": 2.92,
        "job": "Protection",
        "image": "https://cards.scryfall.io/normal/front/c/6/c6548a30-577a-47e7-aa6e-8f6db1f7b78e.jpg?1783915603"
      },
      {
        "name": "Silver Shroud Costume",
        "manaCost": "{2}",
        "mv": 2,
        "typeLine": "Artifact — Equipment",
        "type": "Artifact",
        "text": "Flash\nWhen this Equipment enters, attach it to target creature you control. That creature gains shroud until end of turn. (It can't be the target of spells or abilities.)\nEquipped creature can't be blocked.\nEquip {3}",
        "pt": null,
        "price": 10.88,
        "job": "Protection",
        "image": "https://cards.scryfall.io/normal/front/4/9/49c85e36-de89-4fc0-8058-1eb5bf319c2d.jpg?1783904273"
      },
      {
        "name": "Dragonfire Blade",
        "manaCost": "{1}",
        "mv": 1,
        "typeLine": "Artifact — Equipment",
        "type": "Artifact",
        "text": "Equipped creature gets +2/+2 and has hexproof from monocolored.\nEquip {4}. This ability costs {1} less to activate for each color of the creature it targets.",
        "pt": null,
        "price": 1.66,
        "job": "Protection",
        "image": "https://cards.scryfall.io/normal/front/0/3/031afea3-fbfb-4663-a8cc-9b7eb7b16020.jpg?1783907290"
      }
    ],
    "Theme": [
      {
        "name": "Zulaport Cutthroat",
        "manaCost": "{1}{B}",
        "mv": 2,
        "typeLine": "Creature — Human Rogue Ally",
        "type": "Creature",
        "text": "Whenever this creature or another creature you control dies, each opponent loses 1 life and you gain 1 life.",
        "pt": "1/1",
        "price": 1.47,
        "job": "Theme",
        "image": "https://cards.scryfall.io/normal/front/c/4/c43609fb-3cee-44e0-98d0-3ecaba1d5767.jpg?1783903779"
      },
      {
        "name": "Dauthi Voidwalker",
        "manaCost": "{B}{B}",
        "mv": 2,
        "typeLine": "Creature — Dauthi Rogue",
        "type": "Creature",
        "text": "Shadow (This creature can block or be blocked by only creatures with shadow.)\nIf a card would be put into an opponent's graveyard from anywhere, instead exile it with a void counter on it.\n{T}, Sacrifice this creature: Choose an exiled card an opponent owns with a void counter on it. You may play it this turn without paying its mana cost.",
        "pt": "3/2",
        "price": 5.57,
        "job": "Theme",
        "image": "https://cards.scryfall.io/normal/front/3/5/3573b9a2-7911-475c-8ae7-25bd0dbb7159.jpg?1783907090"
      },
      {
        "name": "Opposition Agent",
        "manaCost": "{2}{B}",
        "mv": 3,
        "typeLine": "Creature — Human Rogue",
        "type": "Creature",
        "text": "Flash\nYou control your opponents while they're searching their libraries.\nWhile an opponent is searching their library, they exile each card they find. You may play those cards for as long as they remain exiled, and you may spend mana as though it were mana of any color to cast them.",
        "pt": "3/2",
        "price": 19.21,
        "job": "Theme",
        "image": "https://cards.scryfall.io/normal/front/0/8/086f97e9-8b62-44f3-b467-149c2ac5ca78.jpg?1783928831"
      },
      {
        "name": "Notion Thief",
        "manaCost": "{2}{U}{B}",
        "mv": 4,
        "typeLine": "Creature — Human Rogue",
        "type": "Creature",
        "text": "Flash\nIf an opponent would draw a card except the first one they draw in each of their draw steps, instead that player skips that draw and you draw a card.",
        "pt": "3/1",
        "price": 1.59,
        "job": "Theme",
        "image": "https://cards.scryfall.io/normal/front/f/6/f675f509-4343-4568-96dd-265626cb6c2b.jpg?1783929456"
      },
      {
        "name": "Tetsuko Umezawa, Fugitive",
        "manaCost": "{1}{U}",
        "mv": 2,
        "typeLine": "Legendary Creature — Human Rogue",
        "type": "Creature",
        "text": "Creatures you control with power or toughness 1 or less can't be blocked.",
        "pt": "1/3",
        "price": 0.19,
        "job": "Theme",
        "image": "https://cards.scryfall.io/normal/front/3/9/3983d71e-3c23-4b36-b331-08e0707d8245.jpg?1789127702"
      }
    ]
  },
  "curve": [
    {
      "mv": "0",
      "deck": 0,
      "precon": 0
    },
    {
      "mv": "1",
      "deck": 6,
      "precon": 4
    },
    {
      "mv": "2",
      "deck": 27,
      "precon": 15
    },
    {
      "mv": "3",
      "deck": 11,
      "precon": 15
    },
    {
      "mv": "4",
      "deck": 11,
      "precon": 11
    },
    {
      "mv": "5",
      "deck": 3,
      "precon": 7
    },
    {
      "mv": "6",
      "deck": 1,
      "precon": 4
    },
    {
      "mv": "7+",
      "deck": 2,
      "precon": 3
    }
  ],
  "comparison": [
    {
      "metric": "Lands",
      "value": 38,
      "low": 37.0,
      "high": 38.0,
      "median": 38,
      "flag": "ok"
    },
    {
      "metric": "Creatures",
      "value": 35,
      "low": 25.0,
      "high": 33.0,
      "median": 29,
      "flag": "high"
    },
    {
      "metric": "Ramp",
      "value": 13,
      "low": 11.0,
      "high": 16.0,
      "median": 13,
      "flag": "ok"
    },
    {
      "metric": "Card draw",
      "value": 12,
      "low": 10.0,
      "high": 14.0,
      "median": 12,
      "flag": "ok"
    },
    {
      "metric": "Removal",
      "value": 9,
      "low": 7.0,
      "high": 12.0,
      "median": 9,
      "flag": "ok"
    },
    {
      "metric": "Board wipes",
      "value": 3,
      "low": 3.0,
      "high": 4.0,
      "median": 3,
      "flag": "ok"
    },
    {
      "metric": "Avg mana value",
      "value": 2.85,
      "low": 3.28,
      "high": 3.73,
      "median": 3.5,
      "flag": "low"
    }
  ]
}
