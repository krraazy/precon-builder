// Sample game for the static playtest screen (step 1): four seats on turn 6. Card data from Scryfall, fetched once on
// 2026-12-18. Step 2 replaces this with a real game built from the player's decks.

import { isLand, type Game, type Seat, type TableCard, type ZoneName } from "@/screens/playtest/types"

const CARDS: Record<string, { name: string; typeLine: string; image: string; artist: string }> = {
  "Anowon, the Ruin Thief": {
    "name": "Anowon, the Ruin Thief",
    "typeLine": "Legendary Creature — Vampire Rogue",
    "image": "https://cards.scryfall.io/normal/front/b/c/bca84fc4-4710-44c8-b90a-73ef888714d8.jpg?1783929494",
    "artist": "Magali Villeneuve"
  },
  "Command Tower": {
    "name": "Command Tower",
    "typeLine": "Land",
    "image": "https://cards.scryfall.io/normal/front/1/a/1ac6cb62-45da-4e9a-84c6-09e6eacf0664.jpg?1789644465",
    "artist": "Josu Solano"
  },
  "Sunken Hollow": {
    "name": "Sunken Hollow",
    "typeLine": "Land — Island Swamp",
    "image": "https://cards.scryfall.io/normal/front/3/a/3a8eef9b-9b03-42cd-a27a-07021bf0b33f.jpg?1783903191",
    "artist": "Pavel Kolomeyets"
  },
  "Island": {
    "name": "Island",
    "typeLine": "Basic Land — Island",
    "image": "https://cards.scryfall.io/normal/front/1/3/1335d293-3dd2-4f13-bd2c-22181f4528ee.jpg?1791578424",
    "artist": "Eren Arik"
  },
  "Swamp": {
    "name": "Swamp",
    "typeLine": "Basic Land — Swamp",
    "image": "https://cards.scryfall.io/normal/front/b/2/b233b117-9369-45c1-80c5-cc857386b6be.jpg?1791578437",
    "artist": "Maojin Lee"
  },
  "Drowned Catacomb": {
    "name": "Drowned Catacomb",
    "typeLine": "Land",
    "image": "https://cards.scryfall.io/normal/front/4/a/4acb0f92-74be-40e8-b70e-61c4aaaeb47b.jpg?1789599912",
    "artist": "Jung Park"
  },
  "Rogue's Passage": {
    "name": "Rogue's Passage",
    "typeLine": "Land",
    "image": "https://cards.scryfall.io/normal/front/4/4/4493b62b-f354-47ff-9dcf-cc6e29de77c6.jpg?1785497634",
    "artist": "David Frasheski"
  },
  "Sol Ring": {
    "name": "Sol Ring",
    "typeLine": "Artifact",
    "image": "https://cards.scryfall.io/normal/front/8/e/8ee443cc-e17a-493b-9c93-1f9e141a30e4.jpg?1789644446",
    "artist": "Titus Lunter"
  },
  "Slither Blade": {
    "name": "Slither Blade",
    "typeLine": "Creature — Snake Rogue",
    "image": "https://cards.scryfall.io/normal/front/8/5/859e5ca5-c184-47ee-a2ea-8075847f46d9.jpg?1783911937",
    "artist": "Zezhou Chen"
  },
  "Soaring Thought-Thief": {
    "name": "Soaring Thought-Thief",
    "typeLine": "Creature — Human Rogue",
    "image": "https://cards.scryfall.io/normal/front/0/d/0d73c9c4-8955-499f-8f87-6500b35b4977.jpg?1783929318",
    "artist": "Lie Setiawan"
  },
  "Oona's Blackguard": {
    "name": "Oona's Blackguard",
    "typeLine": "Creature — Faerie Rogue",
    "image": "https://cards.scryfall.io/normal/front/4/6/4677d5d1-de04-4631-8fcf-5ff754d701b1.jpg?1783929474",
    "artist": "Kev Walker"
  },
  "Blackblade Reforged": {
    "name": "Blackblade Reforged",
    "typeLine": "Legendary Artifact — Equipment",
    "image": "https://cards.scryfall.io/normal/front/2/4/240448cd-c308-49ae-9e4b-0c35adc59fba.jpg?1783921401",
    "artist": "Chris Rahn"
  },
  "Counterspell": {
    "name": "Counterspell",
    "typeLine": "Instant",
    "image": "https://cards.scryfall.io/normal/front/4/f/4f616706-ec97-4923-bb1e-11a69fbaa1f8.jpg?1783909630",
    "artist": "Zack Stella"
  },
  "Drown in the Loch": {
    "name": "Drown in the Loch",
    "typeLine": "Instant",
    "image": "https://cards.scryfall.io/normal/front/e/b/eb7b9762-740b-4c1c-a411-20dbf023aea5.jpg?1783922399",
    "artist": "John Stanko"
  },
  "Zareth San, the Trickster": {
    "name": "Zareth San, the Trickster",
    "typeLine": "Legendary Creature — Merfolk Rogue",
    "image": "https://cards.scryfall.io/normal/front/9/c/9cfe4fbe-277f-410c-9eee-f7617f4cb850.jpg?1783929318",
    "artist": "Zack Stella"
  },
  "Morbid Opportunist": {
    "name": "Morbid Opportunist",
    "typeLine": "Creature — Human Rogue",
    "image": "https://cards.scryfall.io/normal/front/0/8/08838865-a9b6-4323-96a2-0d3a7aba9d3d.jpg?1783903784",
    "artist": "Tyler Walpole"
  },
  "Fellwar Stone": {
    "name": "Fellwar Stone",
    "typeLine": "Artifact",
    "image": "https://cards.scryfall.io/normal/front/b/c/bc99f300-29c0-44e7-9560-7bbd1dda7556.jpg?1789599840",
    "artist": "John Avon"
  },
  "Brainstorm": {
    "name": "Brainstorm",
    "typeLine": "Instant",
    "image": "https://cards.scryfall.io/normal/front/e/c/ec7d6864-7b6b-4f74-8474-9b9ec96b1d33.jpg?1789599806",
    "artist": "Daarken"
  },
  "Evolving Wilds": {
    "name": "Evolving Wilds",
    "typeLine": "Land",
    "image": "https://cards.scryfall.io/normal/front/c/0/c0318a48-30e4-4ef7-be3d-5e561c5ce428.jpg?1783903203",
    "artist": "Rytis Sabaliauskas"
  },
  "Frogtosser Banneret": {
    "name": "Frogtosser Banneret",
    "typeLine": "Creature — Goblin Rogue",
    "image": "https://cards.scryfall.io/normal/front/b/e/bec81e20-b644-421a-9c93-5a3dc52eb88b.jpg?1783929477",
    "artist": "Ralph Horsley"
  },
  "Bojuka Bog": {
    "name": "Bojuka Bog",
    "typeLine": "Land",
    "image": "https://cards.scryfall.io/normal/front/5/5/55b5b094-9d2d-4d96-b90c-78fecdae725a.jpg?1783903734",
    "artist": "Howard Lyon"
  },
  "Lathliss, Dragon Queen": {
    "name": "Lathliss, Dragon Queen",
    "typeLine": "Legendary Creature — Dragon",
    "image": "https://cards.scryfall.io/normal/front/0/c/0cb48015-627b-49cd-8dc3-d446e82b8172.jpg?1783907068",
    "artist": "Alex Konstad"
  },
  "Mountain": {
    "name": "Mountain",
    "typeLine": "Basic Land — Mountain",
    "image": "https://cards.scryfall.io/normal/front/8/5/85177bd7-6c50-48da-b692-ae5fe7bd357c.jpg?1791578439",
    "artist": "VEN"
  },
  "Dragon Tempest": {
    "name": "Dragon Tempest",
    "typeLine": "Enchantment",
    "image": "https://cards.scryfall.io/normal/front/3/9/39ac7ad0-e570-4209-988c-7c0f9b9d2004.jpg?1783907139",
    "artist": "Camille Alquier"
  },
  "Dragonspeaker Shaman": {
    "name": "Dragonspeaker Shaman",
    "typeLine": "Creature — Human Barbarian Shaman",
    "image": "https://cards.scryfall.io/normal/front/7/b/7b0a2799-197e-4d61-ab23-67d974458a05.jpg?1783926111",
    "artist": "Kev Walker"
  },
  "Dragonlord's Servant": {
    "name": "Dragonlord's Servant",
    "typeLine": "Creature — Goblin Shaman",
    "image": "https://cards.scryfall.io/normal/front/b/e/be6fa0dc-74e7-4fad-9bdd-8e986612577a.jpg?1783907072",
    "artist": "Steve Prescott"
  },
  "Thunderbreak Regent": {
    "name": "Thunderbreak Regent",
    "typeLine": "Creature — Dragon",
    "image": "https://cards.scryfall.io/normal/front/0/6/06624919-bb3e-458c-9301-0bb22d8b556c.jpg?1783907054",
    "artist": "Ryan Pancoast"
  },
  "Arcane Signet": {
    "name": "Arcane Signet",
    "typeLine": "Artifact",
    "image": "https://cards.scryfall.io/normal/front/c/6/c6b6117c-faab-4bbb-b851-07bd8061ef03.jpg?1789644435",
    "artist": "Josu Solano"
  },
  "Faithless Looting": {
    "name": "Faithless Looting",
    "typeLine": "Sorcery",
    "image": "https://cards.scryfall.io/normal/front/f/c/fc019ffa-4461-4f3d-ab8d-e4d20e77ca0c.jpg?1783903774",
    "artist": "Gabor Szikszai"
  },
  "Lightning Bolt": {
    "name": "Lightning Bolt",
    "typeLine": "Instant",
    "image": "https://cards.scryfall.io/normal/front/7/6/7673784e-db4b-43a1-8d55-1bb9fc1e284f.jpg?1783903008",
    "artist": "Milivoj Ćeran"
  },
  "Rhys the Redeemed": {
    "name": "Rhys the Redeemed",
    "typeLine": "Legendary Creature — Elf Warrior",
    "image": "https://cards.scryfall.io/normal/front/b/9/b91dadcb-31e9-43b0-b425-c9311af3e9d7.jpg?1783930128",
    "artist": "Steve Prescott"
  },
  "Forest": {
    "name": "Forest",
    "typeLine": "Basic Land — Forest",
    "image": "https://cards.scryfall.io/normal/front/2/e/2e781bfd-f8cb-4d20-b977-4359f3a21311.jpg?1791578317",
    "artist": "Samuele Bandini"
  },
  "Plains": {
    "name": "Plains",
    "typeLine": "Basic Land — Plains",
    "image": "https://cards.scryfall.io/normal/front/0/9/09ac862f-0a51-44dd-b86f-9412b8218b13.jpg?1791578423",
    "artist": "Shahab Alizadeh"
  },
  "Temple Garden": {
    "name": "Temple Garden",
    "typeLine": "Land — Forest Plains",
    "image": "https://cards.scryfall.io/normal/front/b/9/b9b0589d-f327-46a7-8bac-06b7654c547a.jpg?1784036854",
    "artist": "Shahab Alizadeh"
  },
  "Intangible Virtue": {
    "name": "Intangible Virtue",
    "typeLine": "Enchantment",
    "image": "https://cards.scryfall.io/normal/front/7/1/716d82a1-fb5d-4607-b1fa-e8e9edd4dd77.jpg?1783908178",
    "artist": "Clint Cearley"
  },
  "Parallel Lives": {
    "name": "Parallel Lives",
    "typeLine": "Enchantment",
    "image": "https://cards.scryfall.io/normal/front/0/1/01033dae-fec1-41f2-b7f2-cc6a43331790.jpg?1783940912",
    "artist": "Steve Prescott"
  },
  "Elvish Mystic": {
    "name": "Elvish Mystic",
    "typeLine": "Creature — Elf Druid",
    "image": "https://cards.scryfall.io/normal/front/0/8/08b9a296-3b76-4f8f-9d71-7c9af92bb3b4.jpg?1785647413",
    "artist": "Iga Oliwiak"
  },
  "Llanowar Elves": {
    "name": "Llanowar Elves",
    "typeLine": "Creature — Elf Druid",
    "image": "https://cards.scryfall.io/normal/front/6/a/6a0b230b-d391-4998-a3f7-7b158a0ec2cd.jpg?1783909057",
    "artist": "Kev Walker"
  },
  "Swords to Plowshares": {
    "name": "Swords to Plowshares",
    "typeLine": "Instant",
    "image": "https://cards.scryfall.io/normal/front/f/7/f7e12477-d59f-442b-a678-1be746d0b7be.jpg?1789599810",
    "artist": "Jesper Ejsing"
  },
  "Atraxa, Praetors' Voice": {
    "name": "Atraxa, Praetors' Voice",
    "typeLine": "Legendary Creature — Phyrexian Angel Horror",
    "image": "https://cards.scryfall.io/normal/front/d/0/d0d33d52-3d28-4635-b985-51e126289259.jpg?1783930136",
    "artist": "Victor Adame Minguez"
  },
  "Breeding Pool": {
    "name": "Breeding Pool",
    "typeLine": "Land — Forest Island",
    "image": "https://cards.scryfall.io/normal/front/6/3/63e4dc07-c742-41bd-8301-861637908fd1.jpg?1784036820",
    "artist": "Cliff Nielsen"
  },
  "Evolution Sage": {
    "name": "Evolution Sage",
    "typeLine": "Creature — Elf Druid",
    "image": "https://cards.scryfall.io/normal/front/1/d/1d58d08d-cd62-416d-8d8e-7d9c56d5c4da.jpg?1783904546",
    "artist": "Simon Dominic"
  },
  "Astral Cornucopia": {
    "name": "Astral Cornucopia",
    "typeLine": "Artifact",
    "image": "https://cards.scryfall.io/normal/front/1/5/15175742-11ae-4819-a5bd-412084b0b686.jpg?1783903744",
    "artist": "Aleksi Briclot"
  },
  "Deepglow Skate": {
    "name": "Deepglow Skate",
    "typeLine": "Creature — Fish",
    "image": "https://cards.scryfall.io/normal/front/6/f/6fb36f7b-6d31-413d-8392-ae4f8ca3c0c4.jpg?1783906045",
    "artist": "Jason Kang"
  },
  "Cultivate": {
    "name": "Cultivate",
    "typeLine": "Sorcery",
    "image": "https://cards.scryfall.io/normal/front/e/6/e60deb92-f7dd-4f4e-9036-e47dd586f985.jpg?1783903229",
    "artist": "Darius Zablockis"
  },
  "Farseek": {
    "name": "Farseek",
    "typeLine": "Sorcery",
    "image": "https://cards.scryfall.io/normal/front/c/1/c1aac0f5-1d01-4673-b8d3-878d9a1d423c.jpg?1783903231",
    "artist": "Rimas Valeikis"
  }
}

let n = 0
const card = (name: string, more: Partial<TableCard> = {}): TableCard => ({ id: `c${++n}`, ...CARDS[name], ...more })
const tapped = (name: string, more: Partial<TableCard> = {}) => card(name, { tapped: true, ...more })
/** Lays a row of cards out left to right on the battlefield. */
const row = (y: number, cards: TableCard[]) => cards.map((c, i) => ({ ...c, x: 0.25 + i * 1.55, y }))

/** Cards nobody can see: only the count matters in the sample. */
const hidden = (count: number): TableCard[] => Array.from({ length: count }, () => ({ id: `c${++n}`, name: "", typeLine: "", image: null, faceDown: true }))

/** A battlefield given without places: spells on the top row, lands below. */
const placed = (cards: TableCard[] = []) => (cards.some((c) => c.x !== undefined) ? cards : [...row(0.6, cards.filter((c) => !isLand(c))), ...row(2.45, cards.filter(isLand))])

const seat = (id: string, player: string, commander: string, life: number, zones: Partial<Record<ZoneName, TableCard[]>>, more: Partial<Seat> = {}): Seat => ({
  id,
  player,
  commander,
  life,
  poison: 0,
  energy: 0,
  experience: 0,
  storm: 0,
  mana: { W: 0, U: 0, B: 0, R: 0, G: 0, C: 0 },
  casts: 0,
  commanderDamage: {},
  zones: { library: [], hand: [], graveyard: [], exile: [], command: [], ...zones, battlefield: placed(zones.battlefield) },
  ...more,
})

export const game: Game = {
  turn: 6,
  active: "s1",
  viewing: "s1",
  phase: "Main 1",
  seats: [
    seat(
      "s1",
      "Seat 1",
      "Anowon, the Ruin Thief",
      37,
      {
        library: hidden(84),
        hand: [card("Counterspell"), card("Drown in the Loch"), card("Zareth San, the Trickster"), card("Morbid Opportunist"), card("Blackblade Reforged"), card("Bojuka Bog")],
        battlefield: [
          ...row(0.6, [card("Anowon, the Ruin Thief", { commander: true }), tapped("Slither Blade"), tapped("Soaring Thought-Thief"), card("Oona's Blackguard", { counters: [{ label: "+1/+1", n: 1 }] }), tapped("Sol Ring"), card("Fellwar Stone")]),
          ...row(2.45, [tapped("Command Tower"), tapped("Sunken Hollow"), tapped("Island"), card("Swamp"), card("Drowned Catacomb"), card("Rogue's Passage")]),
        ],
        graveyard: [card("Evolving Wilds"), card("Frogtosser Banneret"), card("Brainstorm")],
      },
      { casts: 1, commanderDamage: { s2: 4 }, mana: { W: 0, U: 1, B: 0, R: 0, G: 0, C: 2 } },
    ),
    seat("s2", "Seat 2", "Lathliss, Dragon Queen", 31, {
      library: hidden(86),
      hand: hidden(4),
      command: [card("Lathliss, Dragon Queen", { commander: true })],
      battlefield: [card("Thunderbreak Regent"), card("Dragonspeaker Shaman"), card("Dragonlord's Servant"), card("Dragon Tempest"), card("Arcane Signet"), card("Mountain"), card("Mountain"), card("Mountain"), card("Mountain"), card("Mountain")],
      graveyard: [card("Faithless Looting"), card("Lightning Bolt")],
    }),
    seat("s3", "Seat 3", "Rhys the Redeemed", 40, {
      library: hidden(85),
      hand: hidden(6),
      battlefield: [card("Rhys the Redeemed", { commander: true }), card("Llanowar Elves"), card("Elvish Mystic"), card("Parallel Lives"), card("Intangible Virtue"), card("Temple Garden"), card("Forest"), card("Forest"), card("Plains")],
      graveyard: [card("Swords to Plowshares")],
    }),
    seat("s4", "Seat 4", "Atraxa, Praetors' Voice", 34, {
      library: hidden(84),
      hand: hidden(5),
      command: [card("Atraxa, Praetors' Voice", { commander: true })],
      battlefield: [card("Evolution Sage"), card("Deepglow Skate"), card("Astral Cornucopia", { counters: [{ label: "charge", n: 2 }] }), card("Command Tower"), card("Breeding Pool"), card("Forest"), card("Island"), card("Plains")],
      graveyard: [card("Cultivate"), card("Farseek")],
      exile: [card("Swamp", { faceDown: true })],
    }),
  ],
  log: [
    { id: "e1", turn: 5, seat: "s3", text: "Cast Parallel Lives" },
    { id: "e2", turn: 5, seat: "s3", text: "Passed the turn" },
    { id: "e3", turn: 5, seat: "s4", text: "Played Plains" },
    { id: "e4", turn: 5, seat: "s4", text: "Put a charge counter on Astral Cornucopia (2)" },
    { id: "e5", turn: 5, seat: "s4", text: "Passed the turn" },
    { id: "e6", turn: 6, seat: "s1", text: "Untapped everything" },
    { id: "e7", turn: 6, seat: "s1", text: "Drew a card" },
    { id: "e8", turn: 6, seat: "s1", text: "Played Sunken Hollow" },
    { id: "e9", turn: 6, seat: "s1", text: "Tapped Sol Ring, Command Tower, Sunken Hollow and Island" },
    { id: "e10", turn: 6, seat: "s1", text: "Cast Oona's Blackguard" },
    { id: "e11", turn: 6, seat: "s1", text: "Put a +1/+1 counter on Oona's Blackguard (1)" },
    { id: "e12", turn: 6, seat: "s1", text: "Attacked Seat 2 with Slither Blade and Soaring Thought-Thief" },
    { id: "e13", turn: 6, seat: "s2", text: "Life 35 to 31" },
    { id: "e14", turn: 6, seat: "s2", text: "Milled 4 cards" },
  ],
}
