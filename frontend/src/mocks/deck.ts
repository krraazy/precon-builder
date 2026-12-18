// The sample deck the Decks screen shows until the player starts one, and in the hosted preview, which can't reach
// the app. It is a real page from pcb/decks.py (the same shape as a live deck), exported once on 2026-12-18.
import type { DeckPayload } from "@/api/deck"

export const sampleDeck: DeckPayload = {
 "id": "sample",
 "name": "Anowon's Rogues (sample)",
 "updated": 0,
 "commanders": [
  {
   "name": "Anowon, the Ruin Thief",
   "mana_cost": "{2}{U}{B}",
   "mv": 4,
   "type_line": "Legendary Creature — Vampire Rogue",
   "type": "Creature",
   "ci": "BU",
   "image": "https://cards.scryfall.io/normal/front/b/c/bca84fc4-4710-44c8-b90a-73ef888714d8.jpg?1783929494",
   "oracle_text": "Other Rogues you control get +1/+1.\nWhenever one or more Rogues you control deal combat damage to a player, that player mills a card for each 1 damage dealt to them. If the player mills at least one creature card this way, you draw a card. (To mill a card, a player puts the top card of their library into their graveyard.)",
   "price": 0.49,
   "pt": "2/4",
   "scryfall_uri": "https://scryfall.com/card/znc/1/anowon-the-ruin-thief?utm_source=api",
   "can_lead": true
  }
 ],
 "colors": "UB",
 "cards": [
  {
   "name": "Command Tower",
   "mana_cost": "",
   "mv": 0,
   "type_line": "Land",
   "type": "Land",
   "ci": "",
   "image": "https://cards.scryfall.io/normal/front/1/a/1ac6cb62-45da-4e9a-84c6-09e6eacf0664.jpg?1789644465",
   "oracle_text": "{T}: Add one mana of any color in your commander's color identity.",
   "price": 0.25,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/frc/22/command-tower?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Staple"
   ],
   "flags": []
  },
  {
   "name": "Sol Ring",
   "mana_cost": "{1}",
   "mv": 1,
   "type_line": "Artifact",
   "type": "Artifact",
   "ci": "",
   "image": "https://cards.scryfall.io/normal/front/8/e/8ee443cc-e17a-493b-9c93-1f9e141a30e4.jpg?1789644446",
   "oracle_text": "{T}: Add {C}{C}.",
   "price": 1.42,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/frc/21/sol-ring?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Staple"
   ],
   "flags": []
  },
  {
   "name": "Arcane Signet",
   "mana_cost": "{2}",
   "mv": 2,
   "type_line": "Artifact",
   "type": "Artifact",
   "ci": "",
   "image": "https://cards.scryfall.io/normal/front/c/6/c6b6117c-faab-4bbb-b851-07bd8061ef03.jpg?1789644435",
   "oracle_text": "{T}: Add one mana of any color in your commander's color identity.",
   "price": 0.54,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/frc/20/arcane-signet?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Staple"
   ],
   "flags": []
  },
  {
   "name": "Sunken Hollow",
   "mana_cost": "",
   "mv": 0,
   "type_line": "Land — Island Swamp",
   "type": "Land",
   "ci": "BU",
   "image": "https://cards.scryfall.io/normal/front/3/a/3a8eef9b-9b03-42cd-a27a-07021bf0b33f.jpg?1783903191",
   "oracle_text": "({T}: Add {U} or {B}.)\nThis land enters tapped unless you control two or more basic lands.",
   "price": 0.33,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/msc/271/sunken-hollow?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Staple"
   ],
   "flags": []
  },
  {
   "name": "Path of Ancestry",
   "mana_cost": "",
   "mv": 0,
   "type_line": "Land",
   "type": "Land",
   "ci": "",
   "image": "https://cards.scryfall.io/normal/front/b/1/b1aaa7b0-1cac-4a92-b880-7ef1ac00618f.jpg?1785759407",
   "oracle_text": "This land enters tapped.\n{T}: Add one mana of any color in your commander's color identity. When that mana is spent to cast a creature spell that shares a creature type with your commander, scry 1. (Look at the top card of your library. You may put that card on the bottom.)",
   "price": null,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/mbc/80/path-of-ancestry?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Staple"
   ],
   "flags": []
  },
  {
   "name": "Exotic Orchard",
   "mana_cost": "",
   "mv": 0,
   "type_line": "Land",
   "type": "Land",
   "ci": "",
   "image": "https://cards.scryfall.io/normal/front/d/1/d11c5fe0-1528-4c94-a8cc-42bcab9d7487.jpg?1787743263",
   "oracle_text": "{T}: Add one mana of any color that a land an opponent controls could produce.",
   "price": null,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/mbc/79/exotic-orchard?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Staple"
   ],
   "flags": []
  },
  {
   "name": "Talisman of Dominance",
   "mana_cost": "{2}",
   "mv": 2,
   "type_line": "Artifact",
   "type": "Artifact",
   "ci": "BU",
   "image": "https://cards.scryfall.io/normal/front/7/8/78d5366f-eb6d-4ec1-880b-111872863766.jpg?1789599840",
   "oracle_text": "{T}: Add {C}.\n{T}: Add {U} or {B}. This artifact deals 1 damage to you.",
   "price": 0.49,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/frc/62/talisman-of-dominance?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Staple"
   ],
   "flags": []
  },
  {
   "name": "Evolving Wilds",
   "mana_cost": "",
   "mv": 0,
   "type_line": "Land",
   "type": "Land",
   "ci": "",
   "image": "https://cards.scryfall.io/normal/front/c/0/c0318a48-30e4-4ef7-be3d-5e561c5ce428.jpg?1783903203",
   "oracle_text": "{T}, Sacrifice this land: Search your library for a basic land card, put it onto the battlefield tapped, then shuffle.",
   "price": 0.33,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/msc/240/evolving-wilds?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Staple"
   ],
   "flags": []
  },
  {
   "name": "Frogtosser Banneret",
   "mana_cost": "{1}{B}",
   "mv": 2,
   "type_line": "Creature — Goblin Rogue",
   "type": "Creature",
   "ci": "B",
   "image": "https://cards.scryfall.io/normal/front/b/e/bec81e20-b644-421a-9c93-5a3dc52eb88b.jpg?1783929477",
   "oracle_text": "Haste\nGoblin spells and Rogue spells you cast cost {1} less to cast.",
   "price": 0.34,
   "pt": "1/1",
   "scryfall_uri": "https://scryfall.com/card/znc/43/frogtosser-banneret?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Zareth San, the Trickster",
   "mana_cost": "{3}{U}{B}",
   "mv": 5,
   "type_line": "Legendary Creature — Merfolk Rogue",
   "type": "Creature",
   "ci": "BU",
   "image": "https://cards.scryfall.io/normal/front/9/c/9cfe4fbe-277f-410c-9eee-f7617f4cb850.jpg?1783929318",
   "oracle_text": "Flash\n{2}{U}{B}, Return an unblocked attacking Rogue you control to its owner's hand: Put this card from your hand onto the battlefield tapped and attacking.\nWhenever Zareth San deals combat damage to a player, you may put target permanent card from that player's graveyard onto the battlefield under your control.",
   "price": 0.28,
   "pt": "4/4",
   "scryfall_uri": "https://scryfall.com/card/znr/242/zareth-san-the-trickster?utm_source=api",
   "can_lead": true,
   "qty": 1,
   "tags": [
    "Payoff"
   ],
   "flags": []
  },
  {
   "name": "Dimir Signet",
   "mana_cost": "{2}",
   "mv": 2,
   "type_line": "Artifact",
   "type": "Artifact",
   "ci": "BU",
   "image": "https://cards.scryfall.io/normal/front/0/8/0862060d-3198-4eeb-af8c-efeb27f42a99.jpg?1789599833",
   "oracle_text": "{1}, {T}: Add {U}{B}.",
   "price": 0.31,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/frc/56/dimir-signet?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Staple"
   ],
   "flags": []
  },
  {
   "name": "Mind Stone",
   "mana_cost": "{2}",
   "mv": 2,
   "type_line": "Artifact",
   "type": "Artifact",
   "ci": "",
   "image": "https://cards.scryfall.io/normal/front/b/3/b30a8f92-ce42-4b27-a893-bcf97fde228d.jpg?1785759375",
   "oracle_text": "{T}: Add {C}.\n{1}, {T}, Sacrifice this artifact: Draw a card.",
   "price": null,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/mbc/76/mind-stone?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Staple"
   ],
   "flags": []
  },
  {
   "name": "Commander's Sphere",
   "mana_cost": "{3}",
   "mv": 3,
   "type_line": "Artifact",
   "type": "Artifact",
   "ci": "",
   "image": "https://cards.scryfall.io/normal/front/a/0/a0d50603-e31f-4cd7-b4b6-49847d99eb2e.jpg?1783904531",
   "oracle_text": "{T}: Add one mana of any color in your commander's color identity.\nSacrifice this artifact: Draw a card.",
   "price": 0.3,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/ecc/139/commanders-sphere?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Staple"
   ],
   "flags": []
  },
  {
   "name": "Fellwar Stone",
   "mana_cost": "{2}",
   "mv": 2,
   "type_line": "Artifact",
   "type": "Artifact",
   "ci": "",
   "image": "https://cards.scryfall.io/normal/front/3/e/3ef87948-0ad9-4757-a692-2262c8e24367.jpg?1785759354",
   "oracle_text": "{T}: Add one mana of any color that a land an opponent controls could produce.",
   "price": null,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/mbc/74/fellwar-stone?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Staple"
   ],
   "flags": []
  },
  {
   "name": "Prosperous Thief",
   "mana_cost": "{2}{U}",
   "mv": 3,
   "type_line": "Creature — Human Ninja",
   "type": "Creature",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/d/a/da3f683e-5a28-4ae7-b53b-851b957123ba.jpg?1783923897",
   "oracle_text": "Ninjutsu {1}{U} ({1}{U}, Return an unblocked attacker you control to hand: Put this card onto the battlefield from your hand tapped and attacking.)\nWhenever one or more Ninja or Rogue creatures you control deal combat damage to a player, create a Treasure token. (It's an artifact with \"{T}, Sacrifice this token: Add one mana of any color.\")",
   "price": 0.24,
   "pt": "3/2",
   "scryfall_uri": "https://scryfall.com/card/neo/73/prosperous-thief?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "The Water Crystal",
   "mana_cost": "{2}{U}{U}",
   "mv": 4,
   "type_line": "Legendary Artifact",
   "type": "Artifact",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/e/0/e0af8436-797b-4e1f-b21a-d8e93701c3c9.jpg?1783906626",
   "oracle_text": "Blue spells you cast cost {1} less to cast.\nIf an opponent would mill one or more cards, they mill that many cards plus four instead.\n{4}{U}{U}, {T}: Each opponent mills cards equal to the number of cards in your hand.",
   "price": 4.06,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/fin/85/the-water-crystal?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Payoff"
   ],
   "flags": []
  },
  {
   "name": "Mari, the Killing Quill",
   "mana_cost": "{1}{B}{B}",
   "mv": 3,
   "type_line": "Legendary Creature — Vampire Assassin",
   "type": "Creature",
   "ci": "B",
   "image": "https://cards.scryfall.io/normal/front/6/b/6b4b3c1a-671c-422d-a98c-7d750760ca46.jpg?1783911928",
   "oracle_text": "Whenever a creature an opponent controls dies, exile it with a hit counter on it.\nAssassins, Mercenaries, and Rogues you control have deathtouch and \"Whenever this creature deals combat damage to a player, you may remove a hit counter from a card that player owns in exile. If you do, draw a card and create two Treasure tokens.\"",
   "price": 5.81,
   "pt": "3/2",
   "scryfall_uri": "https://scryfall.com/card/otc/138/mari-the-killing-quill?utm_source=api",
   "can_lead": true,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Emrakul's Messenger",
   "mana_cost": "{1}{U}",
   "mv": 2,
   "type_line": "Creature — Eldrazi Faerie Rogue",
   "type": "Creature",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/f/0/f0f818d7-320c-47b9-a083-40007f3d91ea.jpg?1783911291",
   "oracle_text": "Devoid (This card has no color.)\nFlying\nWhenever you draw your second card each turn, create a 0/1 colorless Eldrazi Spawn creature token with \"Sacrifice this token: Add {C}.\"",
   "price": 0.28,
   "pt": "2/1",
   "scryfall_uri": "https://scryfall.com/card/mh3/61/emrakuls-messenger?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Enabler"
   ],
   "flags": []
  },
  {
   "name": "Enigma Thief",
   "mana_cost": "{5}{U}{U}",
   "mv": 7,
   "type_line": "Creature — Sphinx Rogue",
   "type": "Creature",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/3/5/3536a97f-565b-45c6-a54b-96afd2a268ec.jpg?1783929495",
   "oracle_text": "Prowl {3}{U} (You may cast this spell for its prowl cost if you dealt combat damage to a player this turn with a Sphinx or Rogue.)\nFlying\nWhen this creature enters, for each opponent, return up to one target nonland permanent that player controls to its owner's hand.",
   "price": 0.4,
   "pt": "5/5",
   "scryfall_uri": "https://scryfall.com/card/znc/4/enigma-thief?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Enabler"
   ],
   "flags": []
  },
  {
   "name": "Drown in the Loch",
   "mana_cost": "{U}{B}",
   "mv": 2,
   "type_line": "Instant",
   "type": "Instant",
   "ci": "BU",
   "image": "https://cards.scryfall.io/normal/front/e/b/eb7b9762-740b-4c1c-a411-20dbf023aea5.jpg?1783922399",
   "oracle_text": "Choose one —\n• Counter target spell with mana value less than or equal to the number of cards in its controller's graveyard.\n• Destroy target creature with mana value less than or equal to the number of cards in its controller's graveyard.",
   "price": 1.7,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/clb/842/drown-in-the-loch?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Grim Hireling",
   "mana_cost": "{3}{B}",
   "mv": 4,
   "type_line": "Creature — Tiefling Rogue",
   "type": "Creature",
   "ci": "B",
   "image": "https://cards.scryfall.io/normal/front/3/8/38326f48-548c-4b18-9ad2-0b7c23385deb.jpg?1783922451",
   "oracle_text": "Whenever one or more creatures you control deal combat damage to a player, create two Treasure tokens.\n{B}, Sacrifice X Treasures: Target creature gets -X/-X until end of turn. Activate only as a sorcery.",
   "price": 12.27,
   "pt": "3/2",
   "scryfall_uri": "https://scryfall.com/card/clb/755/grim-hireling?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Rankle, Master of Pranks",
   "mana_cost": "{2}{B}{B}",
   "mv": 4,
   "type_line": "Legendary Creature — Faerie Rogue",
   "type": "Creature",
   "ci": "B",
   "image": "https://cards.scryfall.io/normal/front/4/8/4821d865-2a46-4611-ab93-1a9fdde08302.jpg?1783911926",
   "oracle_text": "Flying, haste\nWhenever Rankle deals combat damage to a player, choose any number —\n• Each player discards a card.\n• Each player loses 1 life and draws a card.\n• Each player sacrifices a creature of their choice.",
   "price": 2.67,
   "pt": "3/3",
   "scryfall_uri": "https://scryfall.com/card/otc/148/rankle-master-of-pranks?utm_source=api",
   "can_lead": true,
   "qty": 1,
   "tags": [
    "Enabler"
   ],
   "flags": []
  },
  {
   "name": "Soul Manipulation",
   "mana_cost": "{1}{U}{B}",
   "mv": 3,
   "type_line": "Instant",
   "type": "Instant",
   "ci": "BU",
   "image": "https://cards.scryfall.io/normal/front/8/c/8c052464-0e9c-4ac6-af50-ef81711972c8.jpg?1783929455",
   "oracle_text": "Choose one or both —\n• Counter target creature spell.\n• Return target creature card from your graveyard to your hand.",
   "price": 0.31,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/znc/100/soul-manipulation?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Feed the Swarm",
   "mana_cost": "{1}{B}",
   "mv": 2,
   "type_line": "Sorcery",
   "type": "Sorcery",
   "ci": "B",
   "image": "https://cards.scryfall.io/normal/front/2/2/2246c098-1071-4cc3-a60a-802406e2827b.jpg?1783904770",
   "oracle_text": "Destroy target creature or enchantment an opponent controls. You lose life equal to that permanent's mana value.",
   "price": 0.24,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/tle/257/feed-the-swarm?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Counterspell",
   "mana_cost": "{U}{U}",
   "mv": 2,
   "type_line": "Instant",
   "type": "Instant",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/4/f/4f616706-ec97-4923-bb1e-11a69fbaa1f8.jpg?1783909630",
   "oracle_text": "Counter target spell.",
   "price": 4.42,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/dsc/114/counterspell?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Price of Fame",
   "mana_cost": "{3}{B}",
   "mv": 4,
   "type_line": "Instant",
   "type": "Instant",
   "ci": "B",
   "image": "https://cards.scryfall.io/normal/front/e/9/e9054114-6740-4e2d-ae40-ccfb5e497d67.jpg?1783913005",
   "oracle_text": "This spell costs {2} less to cast if it targets a legendary creature.\nDestroy target creature.\nSurveil 2. (Look at the top two cards of your library, then put any number of them into your graveyard and the rest on top of your library in any order.)",
   "price": 0.29,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/mkc/135/price-of-fame?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Brazen Borrower // Petty Theft",
   "mana_cost": "{1}{U}{U} // {1}{U}",
   "mv": 3,
   "type_line": "Creature — Faerie Rogue // Instant — Adventure",
   "type": "Creature",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/2/5/25d309d6-9e56-441e-bd29-5c903d5221bf.jpg?1783903792",
   "oracle_text": "Flash\nFlying\nThis creature can block only creatures with flying.\n//\nReturn target nonland permanent an opponent controls to its owner's hand.",
   "price": 0.53,
   "pt": "3/1",
   "scryfall_uri": "https://scryfall.com/card/soc/190/brazen-borrower-petty-theft?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Enabler"
   ],
   "flags": []
  },
  {
   "name": "Aetherize",
   "mana_cost": "{3}{U}",
   "mv": 4,
   "type_line": "Instant",
   "type": "Instant",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/1/e/1e5530fc-0291-4a17-b048-c5d24e6f51d8.jpg?1783909087",
   "oracle_text": "Return all attacking creatures to their owner's hand.",
   "price": 0.48,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/fdn/151/aetherize?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "In Garruk's Wake",
   "mana_cost": "{7}{B}{B}",
   "mv": 9,
   "type_line": "Sorcery",
   "type": "Sorcery",
   "ci": "B",
   "image": "https://cards.scryfall.io/normal/front/5/7/57a6f727-8239-45e6-9dbb-67d2d3c9239d.jpg?1783922445",
   "oracle_text": "Destroy all creatures you don't control and all planeswalkers you don't control.",
   "price": 3.17,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/clb/759/in-garruks-wake?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Singularity Rupture",
   "mana_cost": "{3}{U}{B}{B}",
   "mv": 6,
   "type_line": "Sorcery",
   "type": "Sorcery",
   "ci": "BU",
   "image": "https://cards.scryfall.io/normal/front/a/3/a34012e3-ec7a-4713-a2c2-f8efff49e364.jpg?1783905925",
   "oracle_text": "Destroy all creatures, then any number of target players each mill half their library, rounded down.",
   "price": 1.64,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/eoe/228/singularity-rupture?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Merfolk Windrobber",
   "mana_cost": "{U}",
   "mv": 1,
   "type_line": "Creature — Merfolk Rogue",
   "type": "Creature",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/1/1/112077b8-1514-4320-a70f-b23f3c7ce18a.jpg?1783929392",
   "oracle_text": "Flying\nWhenever this creature deals combat damage to a player, that player mills a card. (They put the top card of their library into their graveyard.)\nSacrifice this creature: Draw a card. Activate only if an opponent has eight or more cards in their graveyard.",
   "price": 0.16,
   "pt": "1/1",
   "scryfall_uri": "https://scryfall.com/card/znr/70/merfolk-windrobber?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Enabler"
   ],
   "flags": []
  },
  {
   "name": "Sygg, River Cutthroat",
   "mana_cost": "{U/B}{U/B}",
   "mv": 2,
   "type_line": "Legendary Creature — Merfolk Rogue",
   "type": "Creature",
   "ci": "BU",
   "image": "https://cards.scryfall.io/normal/front/1/b/1b10e23a-7cf5-47dc-9c51-5cbe444a99c7.jpg?1783929454",
   "oracle_text": "At the beginning of each end step, if an opponent lost 3 or more life this turn, you may draw a card. (Damage causes loss of life.)",
   "price": 3.98,
   "pt": "1/3",
   "scryfall_uri": "https://scryfall.com/card/znc/103/sygg-river-cutthroat?utm_source=api",
   "can_lead": true,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Ghostly Pilferer",
   "mana_cost": "{1}{U}",
   "mv": 2,
   "type_line": "Creature — Spirit Rogue",
   "type": "Creature",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/2/f/2f6a3605-950d-488b-8e4f-e2c339ef48dc.jpg?1783911942",
   "oracle_text": "Whenever this creature becomes untapped, you may pay {2}. If you do, draw a card.\nWhenever an opponent casts a spell from anywhere other than their hand, draw a card.\nDiscard a card: This creature can't be blocked this turn.",
   "price": 2.61,
   "pt": "2/1",
   "scryfall_uri": "https://scryfall.com/card/otc/98/ghostly-pilferer?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Enabler"
   ],
   "flags": []
  },
  {
   "name": "Sure-Footed Infiltrator",
   "mana_cost": "{3}{U}",
   "mv": 4,
   "type_line": "Creature — Merfolk Rogue",
   "type": "Creature",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/0/5/0505053c-8a9c-43ed-b44a-b52c56ba4f77.jpg?1783929385",
   "oracle_text": "Tap another untapped Rogue you control: This creature can't be blocked this turn.\nWhenever this creature deals combat damage to a player, draw a card.",
   "price": 0.14,
   "pt": "2/3",
   "scryfall_uri": "https://scryfall.com/card/znr/83/sure-footed-infiltrator?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Enabler"
   ],
   "flags": []
  },
  {
   "name": "Military Intelligence",
   "mana_cost": "{1}{U}",
   "mv": 2,
   "type_line": "Enchantment",
   "type": "Enchantment",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/2/8/28ba3c56-94f2-4bb3-86e2-e84d5b9fb013.jpg?1783929484",
   "oracle_text": "Whenever you attack with two or more creatures, draw a card.",
   "price": 0.37,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/znc/31/military-intelligence?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Looter il-Kor",
   "mana_cost": "{1}{U}",
   "mv": 2,
   "type_line": "Creature — Kor Rogue",
   "type": "Creature",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/7/0/7083c77c-166f-4c6f-a2ca-dd1b877ff5f7.jpg?1783915695",
   "oracle_text": "Shadow (This creature can block or be blocked by only creatures with shadow.)\nWhenever this creature deals damage to an opponent, draw a card, then discard a card.",
   "price": 0.16,
   "pt": "1/1",
   "scryfall_uri": "https://scryfall.com/card/cmm/102/looter-il-kor?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Enabler"
   ],
   "flags": []
  },
  {
   "name": "Reconnaissance Mission",
   "mana_cost": "{2}{U}{U}",
   "mv": 4,
   "type_line": "Enchantment",
   "type": "Enchantment",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/9/f/9fdd83d4-b473-498f-b45e-174f025e1259.jpg?1783903238",
   "oracle_text": "Whenever a creature you control deals combat damage to a player, you may draw a card.\nCycling {2} ({2}, Discard this card: Draw a card.)",
   "price": 0.36,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/msc/153/reconnaissance-mission?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Distant Melody",
   "mana_cost": "{3}{U}",
   "mv": 4,
   "type_line": "Sorcery",
   "type": "Sorcery",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/f/1/f1d7e8c9-0936-47eb-8996-309e7a7edcad.jpg?1783911526",
   "oracle_text": "Choose a creature type. Draw a card for each permanent you control of that type.",
   "price": 0.34,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/ecc/45/distant-melody?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Shoreline Looter",
   "mana_cost": "{1}{U}",
   "mv": 2,
   "type_line": "Creature — Rat Rogue",
   "type": "Creature",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/d/5/d5bf8cf0-419a-4dc9-9342-aad55c1af05a.jpg?1783910842",
   "oracle_text": "This creature can't be blocked.\nThreshold — Whenever this creature deals combat damage to a player, draw a card. Then discard a card unless there are seven or more cards in your graveyard.",
   "price": 0.37,
   "pt": "1/1",
   "scryfall_uri": "https://scryfall.com/card/blb/70/shoreline-looter?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Enabler"
   ],
   "flags": []
  },
  {
   "name": "Bident of Thassa",
   "mana_cost": "{2}{U}{U}",
   "mv": 4,
   "type_line": "Legendary Enchantment Artifact",
   "type": "Artifact",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/9/4/94751d5e-7693-44af-b1b5-e440677dc7a2.jpg?1783913890",
   "oracle_text": "Whenever a creature you control deals combat damage to a player, you may draw a card.\n{1}{U}, {T}: Creatures your opponents control attack this turn if able.",
   "price": 0.45,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/lcc/146/bident-of-thassa?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Morbid Opportunist",
   "mana_cost": "{2}{B}",
   "mv": 3,
   "type_line": "Creature — Human Rogue",
   "type": "Creature",
   "ci": "B",
   "image": "https://cards.scryfall.io/normal/front/0/8/08838865-a9b6-4323-96a2-0d3a7aba9d3d.jpg?1783903784",
   "oracle_text": "Whenever one or more other creatures die, draw a card. This ability triggers only once each turn.",
   "price": 0.32,
   "pt": "1/3",
   "scryfall_uri": "https://scryfall.com/card/soc/219/morbid-opportunist?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Faerie Mastermind",
   "mana_cost": "{1}{U}",
   "mv": 2,
   "type_line": "Creature — Faerie Rogue",
   "type": "Creature",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/b/c/bc9a7599-3c7d-4b83-bff3-e3d1f20f1b0f.jpg?1783903820",
   "oracle_text": "Flash\nFlying\nWhenever an opponent draws their second card each turn, you draw a card.\n{3}{U}: Each player draws a card.",
   "price": 12.3,
   "pt": "2/1",
   "scryfall_uri": "https://scryfall.com/card/soc/114/faerie-mastermind?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Enabler"
   ],
   "flags": []
  },
  {
   "name": "Swiftfoot Boots",
   "mana_cost": "{2}",
   "mv": 2,
   "type_line": "Artifact — Equipment",
   "type": "Artifact",
   "ci": "",
   "image": "https://cards.scryfall.io/normal/front/0/3/03f7e9fc-8e59-45c1-90fc-1d04d929b292.jpg?1785759388",
   "oracle_text": "Equipped creature has hexproof and haste. (It can't be the target of spells or abilities your opponents control. It can attack and {T} no matter when it came under your control.)\nEquip {1} ({1}: Attach to target creature you control. Equip only as a sorcery.)",
   "price": null,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/mbc/77/swiftfoot-boots?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Soaring Thought-Thief",
   "mana_cost": "{U}{B}",
   "mv": 2,
   "type_line": "Creature — Human Rogue",
   "type": "Creature",
   "ci": "BU",
   "image": "https://cards.scryfall.io/normal/front/0/d/0d73c9c4-8955-499f-8f87-6500b35b4977.jpg?1783929318",
   "oracle_text": "Flash\nFlying\nAs long as an opponent has eight or more cards in their graveyard, Rogues you control get +1/+0.\nWhenever one or more Rogues you control attack, each opponent mills two cards.",
   "price": 0.19,
   "pt": "1/3",
   "scryfall_uri": "https://scryfall.com/card/znr/236/soaring-thought-thief?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Enabler"
   ],
   "flags": []
  },
  {
   "name": "Slither Blade",
   "mana_cost": "{U}",
   "mv": 1,
   "type_line": "Creature — Snake Rogue",
   "type": "Creature",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/8/5/859e5ca5-c184-47ee-a2ea-8075847f46d9.jpg?1783911937",
   "oracle_text": "This creature can't be blocked.",
   "price": 1.45,
   "pt": "1/2",
   "scryfall_uri": "https://scryfall.com/card/otc/114/slither-blade?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Enabler"
   ],
   "flags": []
  },
  {
   "name": "Oona's Blackguard",
   "mana_cost": "{1}{B}",
   "mv": 2,
   "type_line": "Creature — Faerie Rogue",
   "type": "Creature",
   "ci": "B",
   "image": "https://cards.scryfall.io/normal/front/4/6/4677d5d1-de04-4631-8fcf-5ff754d701b1.jpg?1783929474",
   "oracle_text": "Flying\nEach other Rogue creature you control enters with an additional +1/+1 counter on it.\nWhenever a creature you control with a +1/+1 counter on it deals combat damage to a player, that player discards a card.",
   "price": 0.35,
   "pt": "1/1",
   "scryfall_uri": "https://scryfall.com/card/znc/51/oonas-blackguard?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Enabler"
   ],
   "flags": []
  },
  {
   "name": "Expedition Skulker",
   "mana_cost": "{1}{B}",
   "mv": 2,
   "type_line": "Creature — Vampire Rogue",
   "type": "Creature",
   "ci": "B",
   "image": "https://cards.scryfall.io/normal/front/2/9/2966b1f0-3d30-4d92-87e5-f39ceacefbd2.jpg?1783929378",
   "oracle_text": "This creature has deathtouch as long as you control another Rogue. (Any amount of damage it deals to a creature is enough to destroy it.)",
   "price": 0.07,
   "pt": "2/2",
   "scryfall_uri": "https://scryfall.com/card/znr/101/expedition-skulker?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Tribe"
   ],
   "flags": []
  },
  {
   "name": "Triton Shorestalker",
   "mana_cost": "{U}",
   "mv": 1,
   "type_line": "Creature — Merfolk Rogue",
   "type": "Creature",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/5/1/511bff25-3213-42c4-8abd-9eda49f8dc96.jpg?1783911934",
   "oracle_text": "This creature can't be blocked.",
   "price": 0.46,
   "pt": "1/1",
   "scryfall_uri": "https://scryfall.com/card/otc/121/triton-shorestalker?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Enabler"
   ],
   "flags": []
  },
  {
   "name": "Thieves' Guild Enforcer",
   "mana_cost": "{B}",
   "mv": 1,
   "type_line": "Creature — Human Rogue",
   "type": "Creature",
   "ci": "B",
   "image": "https://cards.scryfall.io/normal/front/d/f/df99f770-2c39-4025-a8a2-a5890f61eb53.jpg?1783930698",
   "oracle_text": "Flash\nWhenever this creature or another Rogue you control enters, each opponent mills two cards.\nAs long as an opponent has eight or more cards in their graveyard, this creature gets +2/+1 and has deathtouch.",
   "price": 0.33,
   "pt": "1/1",
   "scryfall_uri": "https://scryfall.com/card/m21/125/thieves-guild-enforcer?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Payoff"
   ],
   "flags": []
  },
  {
   "name": "Invisible Stalker",
   "mana_cost": "{1}{U}",
   "mv": 2,
   "type_line": "Creature — Human Rogue",
   "type": "Creature",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/1/4/14d265aa-c1d8-4faa-b282-5c273ab725fd.jpg?1783929486",
   "oracle_text": "Hexproof (This creature can't be the target of spells or abilities your opponents control.)\nThis creature can't be blocked.",
   "price": 1.19,
   "pt": "1/1",
   "scryfall_uri": "https://scryfall.com/card/znc/27/invisible-stalker?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Enabler"
   ],
   "flags": []
  },
  {
   "name": "Nighthawk Scavenger",
   "mana_cost": "{1}{B}{B}",
   "mv": 3,
   "type_line": "Creature — Vampire Rogue",
   "type": "Creature",
   "ci": "B",
   "image": "https://cards.scryfall.io/normal/front/4/7/47433ce9-1ac6-4359-a5e4-4ec68490cb0c.jpg?1783911927",
   "oracle_text": "Flying, deathtouch, lifelink\nNighthawk Scavenger's power is equal to 1 plus the number of card types among cards in your opponents' graveyards.",
   "price": 0.57,
   "pt": "1+*/3",
   "scryfall_uri": "https://scryfall.com/card/otc/144/nighthawk-scavenger?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Enabler"
   ],
   "flags": []
  },
  {
   "name": "Changeling Outcast",
   "mana_cost": "{B}",
   "mv": 1,
   "type_line": "Creature — Shapeshifter",
   "type": "Creature",
   "ci": "B",
   "image": "https://cards.scryfall.io/normal/front/a/b/ab499df5-ed76-43ad-81b3-70afd0487ccd.jpg?1783911932",
   "oracle_text": "Changeling (This card is every creature type.)\nThis creature can't block and can't be blocked.",
   "price": 2.38,
   "pt": "1/1",
   "scryfall_uri": "https://scryfall.com/card/otc/128/changeling-outcast?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Enabler"
   ],
   "flags": []
  },
  {
   "name": "Deathcult Rogue",
   "mana_cost": "{1}{U/B}{U/B}",
   "mv": 3,
   "type_line": "Creature — Human Rogue",
   "type": "Creature",
   "ci": "BU",
   "image": "https://cards.scryfall.io/normal/front/a/4/a4c186d2-e631-4811-83ea-fdb54e730a5d.jpg?1783940095",
   "oracle_text": "This creature can't be blocked except by Rogues.",
   "price": 0.16,
   "pt": "2/2",
   "scryfall_uri": "https://scryfall.com/card/gtc/218/deathcult-rogue?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Enabler",
    "Tribe"
   ],
   "flags": []
  },
  {
   "name": "Earwig Squad",
   "mana_cost": "{3}{B}{B}",
   "mv": 5,
   "type_line": "Creature — Goblin Rogue",
   "type": "Creature",
   "ci": "B",
   "image": "https://cards.scryfall.io/normal/front/c/1/c12759ab-97c7-406a-bf57-eec74839f8f6.jpg?1783939990",
   "oracle_text": "Prowl {2}{B} (You may cast this for its prowl cost if you dealt combat damage to a player this turn with a Goblin or Rogue.)\nWhen this creature enters, if its prowl cost was paid, search target opponent's library for three cards and exile them. Then that player shuffles.",
   "price": 0.46,
   "pt": "5/3",
   "scryfall_uri": "https://scryfall.com/card/mma/82/earwig-squad?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Tribe"
   ],
   "flags": []
  },
  {
   "name": "Faerie Vandal",
   "mana_cost": "{1}{U}",
   "mv": 2,
   "type_line": "Creature — Faerie Rogue",
   "type": "Creature",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/7/6/7645247b-e65a-4912-ac22-e6a0fa806dd7.jpg?1783923147",
   "oracle_text": "Flash (You may cast this spell any time you could cast an instant.)\nFlying\nWhenever you draw your second card each turn, put a +1/+1 counter on this creature.",
   "price": 0.33,
   "pt": "1/2",
   "scryfall_uri": "https://scryfall.com/card/snc/44/faerie-vandal?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Enabler"
   ],
   "flags": []
  },
  {
   "name": "Marsh Flitter",
   "mana_cost": "{3}{B}",
   "mv": 4,
   "type_line": "Creature — Faerie Rogue",
   "type": "Creature",
   "ci": "B",
   "image": "https://cards.scryfall.io/normal/front/6/4/64da2ec1-fca9-4488-8ac7-78d645a8bf62.jpg?1783929476",
   "oracle_text": "Flying\nWhen this creature enters, create two 1/1 black Goblin Rogue creature tokens.\nSacrifice a Goblin: This creature has base power and toughness 3/3 until end of turn.",
   "price": 0.16,
   "pt": "1/1",
   "scryfall_uri": "https://scryfall.com/card/znc/46/marsh-flitter?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Enabler"
   ],
   "flags": []
  },
  {
   "name": "Mercurial Spelldancer",
   "mana_cost": "{1}{U}",
   "mv": 2,
   "type_line": "Creature — Phyrexian Rogue",
   "type": "Creature",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/c/f/cf28c75d-1fb3-44cc-b651-5b2830e22add.jpg?1783918060",
   "oracle_text": "This creature can't be blocked.\nWhenever you cast a noncreature spell, put an oil counter on this creature.\nWhenever this creature deals combat damage to a player, you may remove two oil counters from it. If you do, when you next cast an instant or sorcery spell this turn, copy that spell. You may choose new targets for the copy.",
   "price": 0.41,
   "pt": "2/1",
   "scryfall_uri": "https://scryfall.com/card/one/61/mercurial-spelldancer?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Enabler"
   ],
   "flags": []
  },
  {
   "name": "Thieving Skydiver",
   "mana_cost": "{1}{U}",
   "mv": 2,
   "type_line": "Creature — Merfolk Rogue",
   "type": "Creature",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/0/6/06996ff1-7f57-4e73-940a-a58c4482cadd.jpg?1783911936",
   "oracle_text": "Kicker {X}. X can't be 0. (You may pay an additional {X} as you cast this spell.)\nFlying\nWhen this creature enters, if it was kicked, gain control of target artifact with mana value X or less. If that artifact is an Equipment, attach it to this creature.",
   "price": 0.39,
   "pt": "2/1",
   "scryfall_uri": "https://scryfall.com/card/otc/118/thieving-skydiver?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Enabler"
   ],
   "flags": []
  },
  {
   "name": "Blackblade Reforged",
   "mana_cost": "{2}",
   "mv": 2,
   "type_line": "Legendary Artifact — Equipment",
   "type": "Artifact",
   "ci": "",
   "image": "https://cards.scryfall.io/normal/front/2/4/240448cd-c308-49ae-9e4b-0c35adc59fba.jpg?1783921401",
   "oracle_text": "Equipped creature gets +1/+1 for each land you control.\nEquip legendary creature {3}\nEquip {7}",
   "price": 3.34,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/dmc/178/blackblade-reforged?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Whispersteel Dagger",
   "mana_cost": "{2}{B}",
   "mv": 3,
   "type_line": "Artifact — Equipment",
   "type": "Artifact",
   "ci": "B",
   "image": "https://cards.scryfall.io/normal/front/2/b/2bcf89c2-32cc-4c26-8fe4-8cf54f5a2675.jpg?1783929493",
   "oracle_text": "Equipped creature gets +2/+0.\nWhenever equipped creature deals combat damage to a player, you may cast a creature spell from that player's graveyard this turn, and you may spend mana as though it were mana of any color to cast that spell.\nEquip {3}",
   "price": 0.31,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/znc/5/whispersteel-dagger?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Payoff"
   ],
   "flags": []
  },
  {
   "name": "Cloak and Dagger",
   "mana_cost": "{2}",
   "mv": 2,
   "type_line": "Kindred Artifact — Rogue Equipment",
   "type": "Artifact",
   "ci": "",
   "image": "https://cards.scryfall.io/normal/front/3/8/38bb3e3c-1a7d-4bc4-b69d-6a8e9f1b3fe7.jpg?1783942775",
   "oracle_text": "Equipped creature gets +2/+0 and has shroud. (It can't be the target of spells or abilities.)\nWhenever a Rogue creature enters, you may attach this Equipment to it.\nEquip {3}",
   "price": 1.19,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/mor/141/cloak-and-dagger?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Butch DeLoria, Tunnel Snake",
   "mana_cost": "{1}{B}",
   "mv": 2,
   "type_line": "Legendary Creature — Human Rogue",
   "type": "Creature",
   "ci": "B",
   "image": "https://cards.scryfall.io/normal/front/d/6/d6ed508c-ff2c-444c-8149-34b29e2fbebe.jpg?1783912408",
   "oracle_text": "Menace (This creature can't be blocked except by two or more creatures.)\nTunnel Snakes Rule! — Whenever Butch DeLoria attacks, it gets +1/+1 until end of turn for each other Rogue and/or Snake you control.\n{1}{B}: Put a menace counter on another target creature. It becomes a Rogue in addition to its other types.",
   "price": 0.31,
   "pt": "2/2",
   "scryfall_uri": "https://scryfall.com/card/pip/43/butch-deloria-tunnel-snake?utm_source=api",
   "can_lead": true,
   "qty": 1,
   "tags": [
    "Enabler"
   ],
   "flags": []
  },
  {
   "name": "Scytheclaw",
   "mana_cost": "{5}",
   "mv": 5,
   "type_line": "Artifact — Equipment",
   "type": "Artifact",
   "ci": "",
   "image": "https://cards.scryfall.io/normal/front/a/1/a1fc07f5-170f-43a1-9f65-a3f702655226.jpg?1783915591",
   "oracle_text": "Living weapon (When this Equipment enters, create a 0/0 black Phyrexian Germ creature token, then attach this to it.)\nEquipped creature gets +1/+1.\nWhenever equipped creature deals combat damage to a player, that player loses half their life, rounded up.\nEquip {3}",
   "price": 0.34,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/cmm/408/scytheclaw?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Bonehoard",
   "mana_cost": "{4}",
   "mv": 4,
   "type_line": "Artifact — Equipment",
   "type": "Artifact",
   "ci": "",
   "image": "https://cards.scryfall.io/normal/front/5/7/57c0258f-f464-4f52-b234-ba44a76d932a.jpg?1783923942",
   "oracle_text": "Living weapon (When this Equipment enters, create a 0/0 black Phyrexian Germ creature token, then attach this to it.)\nEquipped creature gets +X/+X, where X is the number of creature cards in all graveyards.\nEquip {2}",
   "price": 0.92,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/nec/147/bonehoard?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Payoff"
   ],
   "flags": []
  },
  {
   "name": "Shadow Stinger",
   "mana_cost": "{2}{B}",
   "mv": 3,
   "type_line": "Creature — Vampire Rogue",
   "type": "Creature",
   "ci": "B",
   "image": "https://cards.scryfall.io/normal/front/0/9/093e0b1e-2cd9-4743-9c0e-b8f3fbc41798.jpg?1783929367",
   "oracle_text": "Tap another untapped Rogue you control: This creature gains deathtouch until end of turn.\nWhenever this creature deals combat damage to a player, that player mills three cards. (They put the top three cards of their library into their graveyard.)",
   "price": 0.14,
   "pt": "1/4",
   "scryfall_uri": "https://scryfall.com/card/znr/123/shadow-stinger?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Payoff",
    "Tribe"
   ],
   "flags": []
  },
  {
   "name": "Varragoth, Bloodsky Sire",
   "mana_cost": "{2}{B}",
   "mv": 3,
   "type_line": "Legendary Creature — Demon Rogue",
   "type": "Creature",
   "ci": "B",
   "image": "https://cards.scryfall.io/normal/front/e/f/efa8dbf0-4e5a-452b-826f-5813e8cd9d85.jpg?1783928237",
   "oracle_text": "Deathtouch\nBoast — {1}{B}: Target player searches their library for a card, then shuffles and puts that card on top. (Activate only if this creature attacked this turn and only once each turn.)",
   "price": 4.97,
   "pt": "2/3",
   "scryfall_uri": "https://scryfall.com/card/khm/115/varragoth-bloodsky-sire?utm_source=api",
   "can_lead": true,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Rogue's Passage",
   "mana_cost": "",
   "mv": 0,
   "type_line": "Land",
   "type": "Land",
   "ci": "",
   "image": "https://cards.scryfall.io/normal/front/4/4/4493b62b-f354-47ff-9dcf-cc6e29de77c6.jpg?1785497634",
   "oracle_text": "{T}: Add {C}.\n{4}, {T}: Target creature can't be blocked this turn.",
   "price": 0.77,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/hoc/212/rogues-passage?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Drowned Catacomb",
   "mana_cost": "",
   "mv": 0,
   "type_line": "Land",
   "type": "Land",
   "ci": "BU",
   "image": "https://cards.scryfall.io/normal/front/4/a/4acb0f92-74be-40e8-b70e-61c4aaaeb47b.jpg?1789599912",
   "oracle_text": "This land enters tapped unless you control an Island or a Swamp.\n{T}: Add {U} or {B}.",
   "price": 0.41,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/frc/69/drowned-catacomb?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Staple"
   ],
   "flags": []
  },
  {
   "name": "Dimir Aqueduct",
   "mana_cost": "",
   "mv": 0,
   "type_line": "Land",
   "type": "Land",
   "ci": "BU",
   "image": "https://cards.scryfall.io/normal/front/8/4/84bf9d60-64b8-4209-acfe-e07eefc6bf1f.jpg?1783909578",
   "oracle_text": "This land enters tapped.\nWhen this land enters, return a land you control to its owner's hand.\n{T}: Add {U}{B}.",
   "price": 0.37,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/dsc/270/dimir-aqueduct?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Choked Estuary",
   "mana_cost": "",
   "mv": 0,
   "type_line": "Land",
   "type": "Land",
   "ci": "BU",
   "image": "https://cards.scryfall.io/normal/front/0/c/0c37e84e-e7e0-4dfe-bf17-daeb2e434861.jpg?1783903208",
   "oracle_text": "As this land enters, you may reveal an Island or Swamp card from your hand. If you don't, this land enters tapped.\n{T}: Add {U} or {B}.",
   "price": 0.35,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/msc/229/choked-estuary?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Staple"
   ],
   "flags": []
  },
  {
   "name": "Darkwater Catacombs",
   "mana_cost": "",
   "mv": 0,
   "type_line": "Land",
   "type": "Land",
   "ci": "BU",
   "image": "https://cards.scryfall.io/normal/front/0/3/03fbf51d-f622-4629-a228-a03ce7caf500.jpg?1783906991",
   "oracle_text": "{1}, {T}: Add {U}{B}.",
   "price": 0.33,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/tdc/355/darkwater-catacombs?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Staple"
   ],
   "flags": []
  },
  {
   "name": "Bojuka Bog",
   "mana_cost": "",
   "mv": 0,
   "type_line": "Land",
   "type": "Land",
   "ci": "B",
   "image": "https://cards.scryfall.io/normal/front/5/5/55b5b094-9d2d-4d96-b90c-78fecdae725a.jpg?1783903734",
   "oracle_text": "This land enters tapped.\nWhen this land enters, exile target player's graveyard.\n{T}: Add {B}.",
   "price": 1.43,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/soc/363/bojuka-bog?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Staple"
   ],
   "flags": []
  },
  {
   "name": "Underground River",
   "mana_cost": "",
   "mv": 0,
   "type_line": "Land",
   "type": "Land",
   "ci": "BU",
   "image": "https://cards.scryfall.io/normal/front/e/8/e8b05f37-815f-4854-bf82-ca544ca67532.jpg?1789599935",
   "oracle_text": "{T}: Add {C}.\n{T}: Add {U} or {B}. This land deals 1 damage to you.",
   "price": 0.54,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/frc/87/underground-river?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Staple"
   ],
   "flags": []
  },
  {
   "name": "Temple of Deceit",
   "mana_cost": "",
   "mv": 0,
   "type_line": "Land",
   "type": "Land",
   "ci": "BU",
   "image": "https://cards.scryfall.io/normal/front/e/1/e18748ce-e52e-4cd1-89d4-cd2578a0d574.jpg?1783908897",
   "oracle_text": "This land enters tapped.\nWhen this land enters, scry 1. (Look at the top card of your library. You may put that card on the bottom.)\n{T}: Add {U} or {B}.",
   "price": 0.19,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/fdn/697/temple-of-deceit?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Staple"
   ],
   "flags": []
  },
  {
   "name": "Reliquary Tower",
   "mana_cost": "",
   "mv": 0,
   "type_line": "Land",
   "type": "Land",
   "ci": "",
   "image": "https://cards.scryfall.io/normal/front/e/2/e2a27742-08c1-4153-af7f-25a7a98f585e.jpg?1783903721",
   "oracle_text": "You have no maximum hand size.\n{T}: Add {C}.",
   "price": 5.08,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/soc/398/reliquary-tower?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Tainted Isle",
   "mana_cost": "",
   "mv": 0,
   "type_line": "Land",
   "type": "Land",
   "ci": "BU",
   "image": "https://cards.scryfall.io/normal/front/7/0/70e8e7e2-e9ea-4358-805e-c5110c8d8443.jpg?1783909566",
   "oracle_text": "{T}: Add {C}.\n{T}: Add {U} or {B}. Activate only if you control a Swamp.",
   "price": 2.08,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/dsc/303/tainted-isle?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Terramorphic Expanse",
   "mana_cost": "",
   "mv": 0,
   "type_line": "Land",
   "type": "Land",
   "ci": "",
   "image": "https://cards.scryfall.io/normal/front/a/8/a81f924b-0527-4311-8120-9bfff71524f6.jpg?1783903191",
   "oracle_text": "{T}, Sacrifice this land: Search your library for a basic land card, put it onto the battlefield tapped, then shuffle.",
   "price": 0.32,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/msc/273/terramorphic-expanse?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Staple"
   ],
   "flags": []
  },
  {
   "name": "Fetid Pools",
   "mana_cost": "",
   "mv": 0,
   "type_line": "Land — Island Swamp",
   "type": "Land",
   "ci": "BU",
   "image": "https://cards.scryfall.io/normal/front/5/f/5fa4556f-2fdc-42e6-98cb-291cee2ca3ac.jpg?1783903202",
   "oracle_text": "({T}: Add {U} or {B}.)\nThis land enters tapped.\nCycling {2} ({2}, Discard this card: Draw a card.)",
   "price": 0.29,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/msc/243/fetid-pools?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [
    "Staple"
   ],
   "flags": []
  },
  {
   "name": "Dismal Backwater",
   "mana_cost": "",
   "mv": 0,
   "type_line": "Land",
   "type": "Land",
   "ci": "BU",
   "image": "https://cards.scryfall.io/normal/front/0/8/082b52c9-c46e-44d3-b723-546ba528e07b.jpg?1783907280",
   "oracle_text": "This land enters tapped.\nWhen this land enters, you gain 1 life.\n{T}: Add {U} or {B}.",
   "price": 0.16,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/tdm/254/dismal-backwater?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Jwar Isle Refuge",
   "mana_cost": "",
   "mv": 0,
   "type_line": "Land",
   "type": "Land",
   "ci": "BU",
   "image": "https://cards.scryfall.io/normal/front/6/d/6d103181-25a1-4928-ac37-adf11038d5b5.jpg?1783929441",
   "oracle_text": "This land enters tapped.\nWhen this land enters, you gain 1 life.\n{T}: Add {U} or {B}.",
   "price": 0.4,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/znc/133/jwar-isle-refuge?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Shipwreck Marsh",
   "mana_cost": "",
   "mv": 0,
   "type_line": "Land",
   "type": "Land",
   "ci": "BU",
   "image": "https://cards.scryfall.io/normal/front/9/e/9e944c5b-68ac-4a30-bbd4-09a4288319ce.jpg?1788878245",
   "oracle_text": "This land enters tapped unless you control two or more other lands.\n{T}: Add {U} or {B}.",
   "price": 1.48,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/fra/189/shipwreck-marsh?utm_source=api",
   "can_lead": false,
   "qty": 1,
   "tags": [],
   "flags": []
  },
  {
   "name": "Island",
   "mana_cost": "",
   "mv": 0,
   "type_line": "Basic Land — Island",
   "type": "Land",
   "ci": "U",
   "image": "https://cards.scryfall.io/normal/front/1/3/1335d293-3dd2-4f13-bd2c-22181f4528ee.jpg?1791578424",
   "oracle_text": "({T}: Add {U}.)",
   "price": null,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/mdd/294/island?utm_source=api",
   "can_lead": false,
   "qty": 10,
   "tags": [
    "Mana base"
   ],
   "flags": []
  },
  {
   "name": "Swamp",
   "mana_cost": "",
   "mv": 0,
   "type_line": "Basic Land — Swamp",
   "type": "Land",
   "ci": "B",
   "image": "https://cards.scryfall.io/normal/front/b/2/b233b117-9369-45c1-80c5-cc857386b6be.jpg?1791578437",
   "oracle_text": "({T}: Add {B}.)",
   "price": null,
   "pt": null,
   "scryfall_uri": "https://scryfall.com/card/mdd/296/swamp?utm_source=api",
   "can_lead": false,
   "qty": 8,
   "tags": [
    "Mana base"
   ],
   "flags": []
  }
 ],
 "tags": [
  "Enabler",
  "Mana base",
  "Payoff",
  "Staple",
  "Tribe"
 ],
 "stats": {
  "cards": 100,
  "price": 99.77,
  "priced": false,
  "avg_mv": 2.87,
  "curve": [
   {
    "mv": 0,
    "count": 0
   },
   {
    "mv": 1,
    "count": 6
   },
   {
    "mv": 2,
    "count": 27
   },
   {
    "mv": 3,
    "count": 11
   },
   {
    "mv": 4,
    "count": 12
   },
   {
    "mv": 5,
    "count": 3
   },
   {
    "mv": 6,
    "count": 1
   },
   {
    "mv": 7,
    "count": 2
   }
  ],
  "types": [
   {
    "type": "Creature",
    "count": 36
   },
   {
    "type": "Instant",
    "count": 5
   },
   {
    "type": "Sorcery",
    "count": 4
   },
   {
    "type": "Artifact",
    "count": 15
   },
   {
    "type": "Enchantment",
    "count": 2
   },
   {
    "type": "Land",
    "count": 38
   }
  ],
  "colors": [
   {
    "color": "U",
    "pips": 40,
    "sources": 31
   },
   {
    "color": "B",
    "pips": 35,
    "sources": 30
   }
  ]
 },
 "notes": [],
 "unread": [],
 "decklist": "Commander\n1 Anowon, the Ruin Thief\n\nDeck\n1 Command Tower\n1 Sol Ring\n1 Arcane Signet\n1 Sunken Hollow\n1 Path of Ancestry\n1 Exotic Orchard\n1 Talisman of Dominance\n1 Evolving Wilds\n1 Frogtosser Banneret\n1 Zareth San, the Trickster\n1 Dimir Signet\n1 Mind Stone\n1 Commander's Sphere\n1 Fellwar Stone\n1 Prosperous Thief\n1 The Water Crystal\n1 Mari, the Killing Quill\n1 Emrakul's Messenger\n1 Enigma Thief\n1 Drown in the Loch\n1 Grim Hireling\n1 Rankle, Master of Pranks\n1 Soul Manipulation\n1 Feed the Swarm\n1 Counterspell\n1 Price of Fame\n1 Brazen Borrower // Petty Theft\n1 Aetherize\n1 In Garruk's Wake\n1 Singularity Rupture\n1 Merfolk Windrobber\n1 Sygg, River Cutthroat\n1 Ghostly Pilferer\n1 Sure-Footed Infiltrator\n1 Military Intelligence\n1 Looter il-Kor\n1 Reconnaissance Mission\n1 Distant Melody\n1 Shoreline Looter\n1 Bident of Thassa\n1 Morbid Opportunist\n1 Faerie Mastermind\n1 Swiftfoot Boots\n1 Soaring Thought-Thief\n1 Slither Blade\n1 Oona's Blackguard\n1 Expedition Skulker\n1 Triton Shorestalker\n1 Thieves' Guild Enforcer\n1 Invisible Stalker\n1 Nighthawk Scavenger\n1 Changeling Outcast\n1 Deathcult Rogue\n1 Earwig Squad\n1 Faerie Vandal\n1 Marsh Flitter\n1 Mercurial Spelldancer\n1 Thieving Skydiver\n1 Blackblade Reforged\n1 Whispersteel Dagger\n1 Cloak and Dagger\n1 Butch DeLoria, Tunnel Snake\n1 Scytheclaw\n1 Bonehoard\n1 Shadow Stinger\n1 Varragoth, Bloodsky Sire\n1 Rogue's Passage\n1 Drowned Catacomb\n1 Dimir Aqueduct\n1 Choked Estuary\n1 Darkwater Catacombs\n1 Bojuka Bog\n1 Underground River\n1 Temple of Deceit\n1 Reliquary Tower\n1 Tainted Isle\n1 Terramorphic Expanse\n1 Fetid Pools\n1 Dismal Backwater\n1 Jwar Isle Refuge\n1 Shipwreck Marsh\n10 Island\n8 Swamp"
}
