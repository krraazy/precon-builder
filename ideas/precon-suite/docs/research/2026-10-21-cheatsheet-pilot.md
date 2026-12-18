# The cheat-sheet pilot: first-try accuracy against Forge (2026-10-21)

Written by `scripts/cheatsheet_pilot.py` (spec docs/superpowers/specs/2026-10-21-graveyard-pilot-cheatsheets-design.md s.7). One Batch API run per model, effort medium, prompt version 2, schema version 4. Known cards: precon-pool cards Forge reads completely (no cond, no approx); unread cards: from data/user/reader_unread.json, keyword-only cards left out. Exact = the same comparison words as Forge on a line; effect-only = the same effect names. Numbers only.

Loose = exact once the cond flag and the ignorable extras (tapped, whose, other) are dropped: the two readers mark restrictions differently (Forge ignores a wipe's "nonenchantment", Claude flags it with cond).

| model (prompt v) | known cards | schema-valid | lines Forge read | exact | loose | effect-only | cards fully exact | cards fully loose | unread cards | valid | cards with a reading | lines claimed | cost (USD) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 (v1) | 100 | 100% | 129 | 70 (54%) | 77 (60%) | 100 (78%) | 47 (47%) | 53 (53%) | 100 | 93% | 63 (63%) | 84 | 0.027 |
| claude-haiku-5-5 (v2) | 100 | 98% | 129 | 78 (60%) | 84 (65%) | 100 (78%) | 52 (52%) | 57 (57%) | 100 | 95% | 64 (64%) | 86 | 0.028 |
| claude-sonnet-5-5 (v1) | 100 | 100% | 129 | 87 (67%) | 98 (76%) | 107 (83%) | 62 (62%) | 72 (72%) | 100 | 93% | 68 (68%) | 98 | 0.258 |
| claude-sonnet-5-5 (v2) | 100 | 100% | 129 | 85 (66%) | 97 (75%) | 107 (83%) | 59 (59%) | 70 (70%) | 100 | 91% | 65 (65%) | 92 | 0.259 |

## claude-haiku-5-5, prompt v1: disagreements with Forge on the known cards (first 40, loose misses)

Keyword-only cards skipped from the unread sample: 237. Usage: {"input_tokens": 26012, "output_tokens": 85236, "cache_read_input_tokens": 867043, "cache_creation_input_tokens": 4357}.

- **V.A.T.S.**: `choose any number of target creatures with equal toughness. destroy the chosen creatures.` | Forge: spell removal 1 | Claude: -
- **Savvy Hunter**: `sacrifice two foods: draw a card.` | Forge: act draw 1 | Claude: -
- **Architect of the Untamed**: `pay eight {e}: create a 6/6 colorless beast artifact creature token.` | Forge: act tokens 1 p=6 t=6 | Claude: act tokens 6 p=6 t=6
- **Adaptive Omnitool**: `whenever equipped creature attacks, look at the top six cards of your library. you may rev` | Forge: eq_attack draw 1 impulse=True | Claude: -
- **Incremental Blight**: `put a -1/-1 counter on target creature, two -1/-1 counters on another target creature, and` | Forge: spell removal 1 dmg=1; spell removal 1 dmg=2; spell removal 1 dmg=3 | Claude: -
- **Expert-Level Safe**: `when cardname enters, exile the top two cards of your library face down.` | Forge: etb mill 2 who=self | Claude: -
- **Nevinyrral's Disk**: `{1}, {t}: destroy all artifacts, creatures, and enchantments.` | Forge: act wipe 1 | Claude: act wipe 1 any=True
- **Yahenni, Undying Partisan**: `sacrifice another creature: cardname gains indestructible until end of turn.` | Forge: act protect 1 | Claude: act grant 8192 scope=self eot=True
- **Secret Rendezvous**: `you and target opponent each draw three cards.` | Forge: spell draw 3 who=opponent | Claude: spell draw 3; spell draw 3 who=opponent
- **Titans' Vanguard**: `when you cast cardname and whenever cardname attacks, put a +1/+1 counter on each colorles` | Forge: etb counters 1 scope=team; self_attack counters 1 scope=team | Claude: etb counters 1 scope=team of colorless; self_attack counters 1 scope=team of colorless
- **Satyr Wayfinder**: `when cardname enters, reveal the top four cards of your library. you may put a land card f` | Forge: etb draw 1 impulse=True | Claude: etb land 1 cond=True hand=1; etb mill 3 who=self cond=True
- **Black Market Connections**: `• sell contraband — create a treasure token. you lose 1 life.` | Forge: upkeep lose 1 modal=any; upkeep treasure 1 modal=any | Claude: -
- **Black Market Connections**: `• buy information — draw a card. you lose 2 life.` | Forge: upkeep draw 1 modal=any; upkeep lose 2 modal=any | Claude: -
- **Black Market Connections**: `• hire a mercenary — create a 3/2 colorless shapeshifter creature token with changeling. y` | Forge: upkeep lose 3 modal=any; upkeep tokens 1 p=3 t=2 modal=any | Claude: -
- **Sandsteppe War Riders**: `at the beginning of combat on your turn, bolster x, where x is the number of differently n` | Forge: begin_combat counters 1 scope=self | Claude: -
- **Eclipsed Flamekin**: `when cardname enters, look at the top four cards of your library. you may reveal an elemen` | Forge: etb draw 1 impulse=True | Claude: -
- **Arvad the Cursed**: `other legendary creatures you control get +2/+2.` | Forge: static anthem 2 scope=legendary t=2 | Claude: static anthem 2 scope=legendary t=2 of legendary
- **Lost to Legend**: `put target nonland historic permanent into its owner's library fourth from the top. ` | Forge: spell removal 1 any=True | Claude: -
- **Attune with Aether**: `search your library for a basic land card, reveal it, put it into your hand, then shuffle.` | Forge: spell energy 2; spell land 0 hand=1 | Claude: spell energy 2; spell land 1 hand=1
- **Void Rend**: `destroy target nonland permanent.` | Forge: spell removal 1 any=True | Claude: spell removal 1 any=True of nonland
- **Aether Channeler**: `• create a 1/1 white bird creature token with flying.` | Forge: etb tokens 1 p=1 t=1 modal=one | Claude: etb tokens 1 p=1 t=1
- **Aether Channeler**: `• return another target nonland permanent to its owner's hand.` | Forge: etb removal 1 bounce=True any=True modal=one | Claude: etb removal 1 bounce=True any=True
- **Aether Channeler**: `• draw a card.` | Forge: etb draw 1 modal=one | Claude: etb draw 1
- **Queen Marchesa**: `when cardname enters, you become the monarch.` | Forge: end draw 1 monarch=True | Claude: -
- **Valiant Knight**: `{3}{w}{w}: knights you control gain double strike until end of turn.` | Forge: act grant 128 scope=knight eot=True | Claude: act grant 128 scope=knight eot=True of knight
- **Perplexing Test**: `• return all creature tokens to their owners' hands.` | Forge: spell wipe 1 modal=one | Claude: -
- **Perplexing Test**: `• return all nontoken creatures to their owners' hands.` | Forge: spell wipe 1 modal=one | Claude: -
- **Syr Konrad, the Grim**: `whenever another creature dies, or a creature card is put into a graveyard from anywhere o` | Forge: dies drain 1 who=each; to_grave drain 1 who=each from=not_battlefield of creature | Claude: dies drain 1 who=each; leaves_grave drain 1 who=each of creature; to_grave drain 1 who=each from=not_battlefield of creature
- **Syr Konrad, the Grim**: `{1}{b}: each player mills a card. ` | Forge: act mill 1 who=all | Claude: act mill 1 who=each
- **Falkenrath Exterminator**: `{2}{r}: cardname deals damage to target creature equal to the number of +1/+1 counters on ` | Forge: act removal 1 dmg=ctr:p1p1 | Claude: act burn ctr:p1p1
- **Sylvan Scrying**: `search your library for a land card, reveal it, put it into your hand, then shuffle.` | Forge: spell land 0 hand=1 | Claude: spell land 1 hand=1
- **Aerith, Last Ancient**: `raise — at the beginning of your end step, if you gained life this turn, return target cre` | Forge: end return 1 to=battlefield any_grave=True if=all:gained:GE:1:gained:GE:7; end return 1 what=creature to=hand if=all:gained:GE:1:gained:LT:7 | Claude: end return 1 what=creature to=battlefield if=gained:GE:7; end return 1 what=creature to=hand if=all:gained:GE:1:gained:LE:6
- **Reckless Spite**: `destroy two target nonblack creatures. you lose 5 life.` | Forge: spell lose 5; spell removal 1 | Claude: spell lose 5; spell removal 2 of creature
- **Bastion of Remembrance**: `when cardname enters, create a 1/1 white human soldier creature token.` | Forge: etb tokens 1 p=1 t=1 | Claude: etb tokens 1 p=1 t=1 of human soldier
- **Bastion of Remembrance**: `whenever a creature you control dies, each opponent loses 1 life and you gain 1 life.` | Forge: dies drain 1 who=each; dies gain 1 | Claude: dies drain 1 who=each of creature; dies gain 1 of creature
- **Dragon's Hoard**: `{t}, remove a gold counter from cardname: draw a card.` | Forge: act draw 1 | Claude: -
- **Nyxborn Behemoth**: `{1}{g}, sacrifice another enchantment: cardname gains indestructible until end of turn.` | Forge: act protect 1 | Claude: act protect 1 scope=self kind=indestructible
- **Thancred Waters**: `royal guard — when cardname enters, another target legendary permanent you control gains i` | Forge: etb protect 1 | Claude: -
- **Thancred Waters**: `whenever you cast a noncreature spell, cardname gains indestructible until end of turn.` | Forge: cast protect 1 of noncreature | Claude: cast grant 8192 scope=self eot=True of noncreature
- **Acclaimed Contender**: `when cardname enters, if you control another knight, look at the top five cards of your li` | Forge: etb draw 1 impulse=True if=count:knight:GE:1 | Claude: -

Invalid sheets (7): Bronze Guardian (ability 0: a grant with no known keyword 'ward'), Kinjalli's Sunwing (ability 0: a grant with no known keyword 'enters_tapped'), Colonel Autumn (ability 0: a grant with no known keyword 'exploit'), Rhythm of the Wild (ability 0: a grant with no known keyword 'riot'), Loyal Warhound (ability 0: unknown subject word in ['plains']), Blade of Selves (ability 0: a grant with no known keyword 'myriad'), Wilderness Reclamation (ability 0: unknown effect 'untap')

## claude-haiku-5-5, prompt v2: disagreements with Forge on the known cards (first 40, loose misses)

Keyword-only cards skipped from the unread sample: as in the first batch (sample reused). Usage: {"input_tokens": 26012, "output_tokens": 86361, "cache_read_input_tokens": 907440, "cache_creation_input_tokens": 4560}.

- **V.A.T.S.**: `choose any number of target creatures with equal toughness. destroy the chosen creatures.` | Forge: spell removal 1 | Claude: -
- **Adaptive Omnitool**: `whenever equipped creature attacks, look at the top six cards of your library. you may rev` | Forge: eq_attack draw 1 impulse=True | Claude: -
- **Incremental Blight**: `put a -1/-1 counter on target creature, two -1/-1 counters on another target creature, and` | Forge: spell removal 1 dmg=1; spell removal 1 dmg=2; spell removal 1 dmg=3 | Claude: spell counters 1 scope=target kind=m1m1; spell counters 2 scope=target kind=m1m1; spell counters 3 scope=target kind=m1m1
- **Expert-Level Safe**: `when cardname enters, exile the top two cards of your library face down.` | Forge: etb mill 2 who=self | Claude: -
- **Yahenni, Undying Partisan**: `sacrifice another creature: cardname gains indestructible until end of turn.` | Forge: act protect 1 | Claude: act protect 1 scope=self
- **Secret Rendezvous**: `you and target opponent each draw three cards.` | Forge: spell draw 3 who=opponent | Claude: spell draw 3; spell draw 3 who=opponent
- **Titans' Vanguard**: `when you cast cardname and whenever cardname attacks, put a +1/+1 counter on each colorles` | Forge: etb counters 1 scope=team; self_attack counters 1 scope=team | Claude: etb counters 1 scope=team of colorless; self_attack counters 1 scope=team of colorless
- **Satyr Wayfinder**: `when cardname enters, reveal the top four cards of your library. you may put a land card f` | Forge: etb draw 1 impulse=True | Claude: -
- **Black Market Connections**: `• sell contraband — create a treasure token. you lose 1 life.` | Forge: upkeep lose 1 modal=any; upkeep treasure 1 modal=any | Claude: -
- **Black Market Connections**: `• buy information — draw a card. you lose 2 life.` | Forge: upkeep draw 1 modal=any; upkeep lose 2 modal=any | Claude: -
- **Black Market Connections**: `• hire a mercenary — create a 3/2 colorless shapeshifter creature token with changeling. y` | Forge: upkeep lose 3 modal=any; upkeep tokens 1 p=3 t=2 modal=any | Claude: -
- **Sandsteppe War Riders**: `at the beginning of combat on your turn, bolster x, where x is the number of differently n` | Forge: begin_combat counters 1 scope=self | Claude: -
- **Eclipsed Flamekin**: `when cardname enters, look at the top four cards of your library. you may reveal an elemen` | Forge: etb draw 1 impulse=True | Claude: -
- **Arvad the Cursed**: `other legendary creatures you control get +2/+2.` | Forge: static anthem 2 scope=legendary t=2 | Claude: static anthem 2 scope=legendary t=2 of creature legendary
- **Hraesvelgr of the First Brood**: `shiva's aid — when cardname enters and whenever you cast a noncreature spell, target creat` | Forge: cast grant 4 scope=target eot=True of noncreature; cast pump 1 scope=target of noncreature; etb grant 4 scope=target eot=True; etb pump 1 scope=target | Claude: cast pump 1 scope=target of noncreature; etb pump 1 scope=target
- **Coercive Impetus**: `whenever enchanted creature attacks, you draw a card and lose 1 life.` | Forge: eq_attack draw 1; eq_attack lose 1 | Claude: eq_attack draw 1; eq_attack lose 1 who=self
- **Lost to Legend**: `put target nonland historic permanent into its owner's library fourth from the top. ` | Forge: spell removal 1 any=True | Claude: -
- **Lessons from Life**: `draw three cards. you may put a land card from your hand onto the battlefield tapped.` | Forge: spell draw 3; spell land 1 from_hand=True | Claude: spell draw 3; spell land 1 from_hand=True tapped=True of land
- **Attune with Aether**: `search your library for a basic land card, reveal it, put it into your hand, then shuffle.` | Forge: spell energy 2; spell land 0 hand=1 | Claude: spell energy 2; spell land 1 hand=1
- **Queen Marchesa**: `when cardname enters, you become the monarch.` | Forge: end draw 1 monarch=True | Claude: -
- **Valiant Knight**: `{3}{w}{w}: knights you control gain double strike until end of turn.` | Forge: act grant 128 scope=knight eot=True | Claude: act grant 128 scope=knight eot=True of knight
- **Perplexing Test**: `• return all creature tokens to their owners' hands.` | Forge: spell wipe 1 modal=one | Claude: -
- **Perplexing Test**: `• return all nontoken creatures to their owners' hands.` | Forge: spell wipe 1 modal=one | Claude: -
- **Extinguish All Hope**: `destroy all nonenchantment creatures.` | Forge: spell wipe 1 | Claude: -
- **Syr Konrad, the Grim**: `whenever another creature dies, or a creature card is put into a graveyard from anywhere o` | Forge: dies drain 1 who=each; to_grave drain 1 who=each from=not_battlefield of creature | Claude: dies drain 1 who=each; leaves_grave drain 1 who=each of creature; to_grave drain 1 who=each from=not_battlefield of creature
- **Syr Konrad, the Grim**: `{1}{b}: each player mills a card. ` | Forge: act mill 1 who=all | Claude: act mill 1 who=each
- **Falkenrath Exterminator**: `{2}{r}: cardname deals damage to target creature equal to the number of +1/+1 counters on ` | Forge: act removal 1 dmg=ctr:p1p1 | Claude: act burn ctr:p1p1
- **Sylvan Scrying**: `search your library for a land card, reveal it, put it into your hand, then shuffle.` | Forge: spell land 0 hand=1 | Claude: spell land 1 hand=1
- **Aerith, Last Ancient**: `raise — at the beginning of your end step, if you gained life this turn, return target cre` | Forge: end return 1 to=battlefield any_grave=True if=all:gained:GE:1:gained:GE:7; end return 1 what=creature to=hand if=all:gained:GE:1:gained:LT:7 | Claude: end return 1 cond=True what=creature to=hand if=gained:GE:1; end return 1 what=creature to=battlefield if=gained:GE:7
- **Reckless Spite**: `destroy two target nonblack creatures. you lose 5 life.` | Forge: spell lose 5; spell removal 1 | Claude: spell lose 5 who=self
- **Ongoing Investigation**: `{1}{g}, exile a creature card from your graveyard: investigate. you gain 2 life.` | Forge: act draw 1 clue=True; act gain 2 | Claude: -
- **Dragon's Hoard**: `{t}, remove a gold counter from cardname: draw a card.` | Forge: act draw 1 | Claude: -
- **Nyxborn Behemoth**: `{1}{g}, sacrifice another enchantment: cardname gains indestructible until end of turn.` | Forge: act protect 1 | Claude: act protect 1 scope=self
- **Thancred Waters**: `royal guard — when cardname enters, another target legendary permanent you control gains i` | Forge: etb protect 1 | Claude: -
- **Thancred Waters**: `whenever you cast a noncreature spell, cardname gains indestructible until end of turn.` | Forge: cast protect 1 of noncreature | Claude: cast protect 1 scope=self of noncreature
- **Acclaimed Contender**: `when cardname enters, if you control another knight, look at the top five cards of your li` | Forge: etb draw 1 impulse=True if=count:knight:GE:1 | Claude: -
- **Juri, Master of the Revue**: `when cardname dies, it deals damage equal to its power to any target.` | Forge: self_dies burn stat:power:it | Claude: self_dies burn stat:power:self who=one
- **Ion Storm**: `{1}{r}, remove a +1/+1 counter or a charge counter from a permanent you control: cardname ` | Forge: act burn 2; act burn 2 | Claude: act burn 2
- **Sophia, Dogged Detective**: `{1}, sacrifice an artifact token: put a +1/+1 counter on each dog you control.` | Forge: act counters 1 scope=team | Claude: act counters 1 scope=team of dog
- **Cryptbreaker**: `tap three untapped zombies you control: you draw a card and lose 1 life.` | Forge: act draw 1; act lose 1 | Claude: -

Invalid sheets (7): Extinguish All Hope (ability 0: unknown subject word in ['nonenchantment', 'creature']), Reckless Spite (ability 0: unknown subject word in ['nonblack']), Bronze Guardian (ability 0: a grant with no known keyword 'ward'), Colonel Autumn (ability 0: a grant with no known keyword 'exploit'), Rhythm of the Wild (ability 0: a grant with no known keyword 'riot'), Blade of Selves (ability 0: a grant with no known keyword 'myriad'), Wilderness Reclamation (ability 0: unknown effect 'untap')

## claude-sonnet-5-5, prompt v1: disagreements with Forge on the known cards (first 40, loose misses)

Keyword-only cards skipped from the unread sample: 237. Usage: {"input_tokens": 26012, "output_tokens": 27893, "cache_read_input_tokens": 867043, "cache_creation_input_tokens": 4357}.

- **Adaptive Omnitool**: `whenever equipped creature attacks, look at the top six cards of your library. you may rev` | Forge: eq_attack draw 1 impulse=True | Claude: -
- **Incremental Blight**: `put a -1/-1 counter on target creature, two -1/-1 counters on another target creature, and` | Forge: spell removal 1 dmg=1; spell removal 1 dmg=2; spell removal 1 dmg=3 | Claude: spell removal 1 cond=True
- **Expert-Level Safe**: `when cardname enters, exile the top two cards of your library face down.` | Forge: etb mill 2 who=self | Claude: -
- **Satyr Wayfinder**: `when cardname enters, reveal the top four cards of your library. you may put a land card f` | Forge: etb draw 1 impulse=True | Claude: etb land 0 cond=True hand=1; etb mill 3 who=self cond=True
- **Black Market Connections**: `• sell contraband — create a treasure token. you lose 1 life.` | Forge: upkeep lose 1 modal=any; upkeep treasure 1 modal=any | Claude: -
- **Black Market Connections**: `• buy information — draw a card. you lose 2 life.` | Forge: upkeep draw 1 modal=any; upkeep lose 2 modal=any | Claude: -
- **Black Market Connections**: `• hire a mercenary — create a 3/2 colorless shapeshifter creature token with changeling. y` | Forge: upkeep lose 3 modal=any; upkeep tokens 1 p=3 t=2 modal=any | Claude: -
- **Sandsteppe War Riders**: `at the beginning of combat on your turn, bolster x, where x is the number of differently n` | Forge: begin_combat counters 1 scope=self | Claude: -
- **Eclipsed Flamekin**: `when cardname enters, look at the top four cards of your library. you may reveal an elemen` | Forge: etb draw 1 impulse=True | Claude: -
- **Lost to Legend**: `put target nonland historic permanent into its owner's library fourth from the top. ` | Forge: spell removal 1 any=True | Claude: spell removal 1 bounce=True cond=True any=True
- **Aether Channeler**: `• create a 1/1 white bird creature token with flying.` | Forge: etb tokens 1 p=1 t=1 modal=one | Claude: etb tokens 1 p=1 t=1
- **Aether Channeler**: `• return another target nonland permanent to its owner's hand.` | Forge: etb removal 1 bounce=True any=True modal=one | Claude: etb removal 1 bounce=True any=True
- **Aether Channeler**: `• draw a card.` | Forge: etb draw 1 modal=one | Claude: etb draw 1
- **Queen Marchesa**: `when cardname enters, you become the monarch.` | Forge: end draw 1 monarch=True | Claude: -
- **Perplexing Test**: `• return all creature tokens to their owners' hands.` | Forge: spell wipe 1 modal=one | Claude: -
- **Perplexing Test**: `• return all nontoken creatures to their owners' hands.` | Forge: spell wipe 1 modal=one | Claude: -
- **Syr Konrad, the Grim**: `whenever another creature dies, or a creature card is put into a graveyard from anywhere o` | Forge: dies drain 1 who=each; to_grave drain 1 who=each from=not_battlefield of creature | Claude: dies drain 1 who=each of creature; leaves_grave drain 1 who=each of creature; to_grave drain 1 who=each from=not_battlefield of creature
- **Falkenrath Exterminator**: `{2}{r}: cardname deals damage to target creature equal to the number of +1/+1 counters on ` | Forge: act removal 1 dmg=ctr:p1p1 | Claude: act removal 1 dmg=1
- **Aerith, Last Ancient**: `raise — at the beginning of your end step, if you gained life this turn, return target cre` | Forge: end return 1 to=battlefield any_grave=True if=all:gained:GE:1:gained:GE:7; end return 1 what=creature to=hand if=all:gained:GE:1:gained:LT:7 | Claude: end return 1 what=creature to=battlefield if=gained:GE:7; end return 1 what=creature to=hand if=gained:GE:1
- **Nyxborn Behemoth**: `{1}{g}, sacrifice another enchantment: cardname gains indestructible until end of turn.` | Forge: act protect 1 | Claude: act grant 8192 scope=self eot=True
- **Thancred Waters**: `royal guard — when cardname enters, another target legendary permanent you control gains i` | Forge: etb protect 1 | Claude: etb grant 8192 scope=target eot=True
- **Thancred Waters**: `whenever you cast a noncreature spell, cardname gains indestructible until end of turn.` | Forge: cast protect 1 of noncreature | Claude: cast grant 8192 scope=self eot=True of noncreature
- **Acclaimed Contender**: `when cardname enters, if you control another knight, look at the top five cards of your li` | Forge: etb draw 1 impulse=True if=count:knight:GE:1 | Claude: -
- **Juri, Master of the Revue**: `when cardname dies, it deals damage equal to its power to any target.` | Forge: self_dies burn stat:power:it | Claude: self_dies burn stat:power:self
- **Ion Storm**: `{1}{r}, remove a +1/+1 counter or a charge counter from a permanent you control: cardname ` | Forge: act burn 2; act burn 2 | Claude: -
- **Sophia, Dogged Detective**: `whenever a dog you control deals combat damage to a player, create a food token, then inve` | Forge: hit draw 1 clue=True of dog; hit food 1 of dog | Claude: hit draw 0 clue=True of dog; hit food 1 of dog
- **Cryptbreaker**: `tap three untapped zombies you control: you draw a card and lose 1 life.` | Forge: act draw 1; act lose 1 | Claude: -
- **Millikin**: `{t}, mill a card: add {c}. ` | Forge: act mana 1 | Claude: act mana 1; act mill 1 who=self
- **Perilous Vault**: `{5}, {t}, exile cardname: exile all nonland permanents.` | Forge: act wipe 1 | Claude: -
- **Tishana, Voice of Thunder**: `when cardname enters, draw a card for each creature you control.` | Forge: etb draw count: | Claude: etb draw count:creature
- **Nightshade Harvester**: `whenever a land an opponent controls enters, that player loses 1 life. put a +1/+1 counter` | Forge: enters counters 1 scope=self of land; enters drain 1 who=one of land | Claude: -

Invalid sheets (7): Hammer of Nazahn (ability 0: unknown effect 'equip'), Overgrown Battlement (ability 0: unreadable amount 'count:defender'), Pest Infestation (ability 1: unreadable amount 'x*2'), Bronze Guardian (ability 0: a grant with no known keyword 'ward'), Colonel Autumn (ability 0: a grant with no known keyword 'exploit'), Rhythm of the Wild (ability 0: a grant with no known keyword 'riot'), Blade of Selves (ability 0: a grant with no known keyword 'myriad')

## claude-sonnet-5-5, prompt v2: disagreements with Forge on the known cards (first 40, loose misses)

Keyword-only cards skipped from the unread sample: as in the first batch (sample reused). Usage: {"input_tokens": 26012, "output_tokens": 27250, "cache_read_input_tokens": 907440, "cache_creation_input_tokens": 4560}.

- **Adaptive Omnitool**: `whenever equipped creature attacks, look at the top six cards of your library. you may rev` | Forge: eq_attack draw 1 impulse=True | Claude: -
- **Incremental Blight**: `put a -1/-1 counter on target creature, two -1/-1 counters on another target creature, and` | Forge: spell removal 1 dmg=1; spell removal 1 dmg=2; spell removal 1 dmg=3 | Claude: -
- **Expert-Level Safe**: `when cardname enters, exile the top two cards of your library face down.` | Forge: etb mill 2 who=self | Claude: -
- **Yahenni, Undying Partisan**: `sacrifice another creature: cardname gains indestructible until end of turn.` | Forge: act protect 1 | Claude: act grant 8192 scope=self eot=True
- **Secret Rendezvous**: `you and target opponent each draw three cards.` | Forge: spell draw 3 who=opponent | Claude: spell draw 3; spell draw 3 who=opponent
- **Satyr Wayfinder**: `when cardname enters, reveal the top four cards of your library. you may put a land card f` | Forge: etb draw 1 impulse=True | Claude: etb land 0 hand=1; etb mill 3 who=self
- **Black Market Connections**: `• sell contraband — create a treasure token. you lose 1 life.` | Forge: upkeep lose 1 modal=any; upkeep treasure 1 modal=any | Claude: -
- **Black Market Connections**: `• buy information — draw a card. you lose 2 life.` | Forge: upkeep draw 1 modal=any; upkeep lose 2 modal=any | Claude: -
- **Black Market Connections**: `• hire a mercenary — create a 3/2 colorless shapeshifter creature token with changeling. y` | Forge: upkeep lose 3 modal=any; upkeep tokens 1 p=3 t=2 modal=any | Claude: -
- **Sandsteppe War Riders**: `at the beginning of combat on your turn, bolster x, where x is the number of differently n` | Forge: begin_combat counters 1 scope=self | Claude: begin_combat counters 1 scope=target cond=True
- **Eclipsed Flamekin**: `when cardname enters, look at the top four cards of your library. you may reveal an elemen` | Forge: etb draw 1 impulse=True | Claude: -
- **Lost to Legend**: `put target nonland historic permanent into its owner's library fourth from the top. ` | Forge: spell removal 1 any=True | Claude: spell removal 1 bounce=True cond=True any=True
- **Queen Marchesa**: `when cardname enters, you become the monarch.` | Forge: end draw 1 monarch=True | Claude: etb draw 0 monarch=True
- **Perplexing Test**: `• return all creature tokens to their owners' hands.` | Forge: spell wipe 1 modal=one | Claude: -
- **Perplexing Test**: `• return all nontoken creatures to their owners' hands.` | Forge: spell wipe 1 modal=one | Claude: -
- **Syr Konrad, the Grim**: `whenever another creature dies, or a creature card is put into a graveyard from anywhere o` | Forge: dies drain 1 who=each; to_grave drain 1 who=each from=not_battlefield of creature | Claude: dies drain 1 who=each of creature; leaves_grave drain 1 who=each of creature; to_grave drain 1 who=each from=not_battlefield of creature
- **Syr Konrad, the Grim**: `{1}{b}: each player mills a card. ` | Forge: act mill 1 who=all | Claude: act mill 1 who=each
- **Aerith, Last Ancient**: `raise — at the beginning of your end step, if you gained life this turn, return target cre` | Forge: end return 1 to=battlefield any_grave=True if=all:gained:GE:1:gained:GE:7; end return 1 what=creature to=hand if=all:gained:GE:1:gained:LT:7 | Claude: end return 1 what=creature to=battlefield if=gained:GE:7; end return 1 what=creature to=hand if=all:gained:GE:1:gained:LT:7
- **Nyxborn Behemoth**: `{1}{g}, sacrifice another enchantment: cardname gains indestructible until end of turn.` | Forge: act protect 1 | Claude: act grant 8192 scope=self eot=True
- **Thancred Waters**: `royal guard — when cardname enters, another target legendary permanent you control gains i` | Forge: etb protect 1 | Claude: etb grant 8192 scope=target eot=True of legendary
- **Thancred Waters**: `whenever you cast a noncreature spell, cardname gains indestructible until end of turn.` | Forge: cast protect 1 of noncreature | Claude: cast grant 8192 scope=self eot=True of noncreature
- **Acclaimed Contender**: `when cardname enters, if you control another knight, look at the top five cards of your li` | Forge: etb draw 1 impulse=True if=count:knight:GE:1 | Claude: -
- **Juri, Master of the Revue**: `when cardname dies, it deals damage equal to its power to any target.` | Forge: self_dies burn stat:power:it | Claude: self_dies burn stat:power:self
- **Ion Storm**: `{1}{r}, remove a +1/+1 counter or a charge counter from a permanent you control: cardname ` | Forge: act burn 2; act burn 2 | Claude: -
- **Sophia, Dogged Detective**: `whenever a dog you control deals combat damage to a player, create a food token, then inve` | Forge: hit draw 1 clue=True of dog; hit food 1 of dog | Claude: hit draw 0 clue=True of dog; hit food 1 of dog
- **Millikin**: `{t}, mill a card: add {c}. ` | Forge: act mana 1 | Claude: act mana 1; act mill 1 who=self
- **Everything Comes to Dust**: `exile all creatures except those that share a creature type with a creature that convoked ` | Forge: spell wipe 1 | Claude: spell wipe 1 cond=True any=True
- **Perilous Vault**: `{5}, {t}, exile cardname: exile all nonland permanents.` | Forge: act wipe 1 | Claude: -
- **Skinrender**: `when cardname enters, put three -1/-1 counters on target creature.` | Forge: etb removal 1 dmg=3 | Claude: etb removal 1
- **Magma Opus**: `cardname deals 4 damage divided as you choose among any number of targets. tap two target ` | Forge: spell burn 4; spell draw 2; spell tap 2; spell tokens 1 p=4 t=4 | Claude: spell burn 4; spell draw 2; spell tokens 1 p=4 t=4
- **Tishana, Voice of Thunder**: `when cardname enters, draw a card for each creature you control.` | Forge: etb draw count: | Claude: etb draw count:creature
- **Nightshade Harvester**: `whenever a land an opponent controls enters, that player loses 1 life. put a +1/+1 counter` | Forge: enters counters 1 scope=self of land; enters drain 1 who=one of land | Claude: -

Invalid sheets (9): Overgrown Battlement (ability 0: unreadable amount 'count:defender'), Path of the Pyromancer (ability 2: unreadable amount 'count:hand+1'), Pest Infestation (ability 1: unreadable amount 'x*2'), Bronze Guardian (ability 0: a grant with no known keyword 'ward 2'), Alibou, Ancient Witness (ability 1: unknown subject word in ['artifact creature']), Colonel Autumn (ability 0: a grant with no known keyword 'exploit'), Rhythm of the Wild (ability 0: a grant with no known keyword 'riot'), Blade of Selves (ability 0: a grant with no known keyword 'myriad'), Brightcap Badger // Fungus Frolic (ability 0: unknown subject word in ['fungus', 'saproling'])
