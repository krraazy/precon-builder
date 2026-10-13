"""Card role classification.

Every nonland card gets a set of functional roles (multi-label) and exactly one
*primary* role, which is what the deck skeleton counts against. Roles come from
Scryfall Tagger oracle tags first, with oracle-text heuristics as a fallback for
cards the tagger hasn't covered yet (brand new sets).
"""
import re

# Skeleton slots, in priority order for picking a card's primary role.
# Removal beats ramp: Path to Exile / Beast Within are tagged "ramp" too (they give the opponent mana).
PRIMARY_ORDER = ["wipe", "removal", "ramp", "draw", "protection", "tutor", "synergy"]

TAG_TO_ROLE = {
    "ramp": "ramp", "mana-rock": "ramp", "mana-dork": "ramp", "land-ramp": "ramp", "cost-reducer": "ramp",
    "draw": "draw", "card-advantage": "draw", "repeatable-draw": "draw",
    "removal": "removal", "spot-removal": "removal", "creature-removal": "removal",
    "artifact-removal": "removal", "enchantment-removal": "removal", "counterspell": "removal",
    "board-wipe": "wipe",
    "protection": "protection", "hexproof": "protection", "indestructible": "protection",
    "tutor": "tutor",
}

_RX = {
    "ramp": re.compile(r"add \{|add one mana|search your library for (a|up to \w+) basic land|"
                       r"put (a|up to \w+) land cards? .* onto the battlefield", re.I),
    "draw": re.compile(r"draws? (a|two|three|\w+) cards?|draw cards? equal", re.I),
    "removal": re.compile(r"(destroy|exile) target (creature|artifact|enchantment|permanent|nonland)|"
                          r"counter target spell|deals? \w+ damage to (any target|target creature)", re.I),
    "wipe": re.compile(r"(destroy|exile) all (creatures|nonland permanents|artifacts|enchantments)|"
                       r"all creatures get -\d+/-\d+|each player sacrifices", re.I),
    "protection": re.compile(r"(gain|have) (hexproof|indestructible|shroud|protection)", re.I),
    "tutor": re.compile(r"search your library for (a|an) (?!basic land)(?!land)", re.I),
}

TAPPED_RX = re.compile(r"enters (the battlefield )?tapped", re.I)
CONDITIONAL_TAPPED_RX = re.compile(r"enters (the battlefield )?tapped unless|"
                                   r"if you control two or more other lands, .* enters tapped|"
                                   r"you may pay 2 life\. if you don't, it enters tapped", re.I)


def is_land(card):
    return "Land" in (card.get("type_line") or "").split("//")[0]


def roles_for(card, tags):
    """Multi-label roles for one card. `tags` = set of our tag names."""
    if is_land(card):
        return {"land"}
    roles = {TAG_TO_ROLE[t] for t in tags if t in TAG_TO_ROLE}
    if not tags:  # tagger hasn't seen it yet: fall back to text
        text = card.get("oracle_text") or ""
        roles = {r for r, rx in _RX.items() if rx.search(text)}
        # mana creatures/rocks that only make mana for the commander's cost are still ramp
    # a sweeper is not also "spot removal" for skeleton purposes
    if "wipe" in roles:
        roles.discard("removal")
    return roles or {"synergy"}


def primary_role(roles):
    for r in ["land"] + PRIMARY_ORDER:
        if r in roles:
            return r
    return "synergy"


def land_kind(card):
    """basic | tapped | conditional | untapped | utility"""
    tl = card.get("type_line") or ""
    if "Basic" in tl:
        return "basic"
    text = card.get("oracle_text") or ""
    if CONDITIONAL_TAPPED_RX.search(text):
        return "conditional"
    if TAPPED_RX.search(text):
        return "tapped"
    produced = card.get("produced_mana") or []
    if not produced or produced == ["C"]:
        return "utility"
    return "untapped"


def card_types(card):
    front = (card.get("type_line") or "").split("//")[0]
    return [t for t in ("Creature", "Planeswalker", "Battle", "Instant", "Sorcery", "Artifact", "Enchantment", "Land")
            if t in front]


def primary_type(card):
    ts = card_types(card)
    for t in ("Land", "Creature", "Planeswalker", "Battle", "Instant", "Sorcery", "Artifact", "Enchantment"):
        if t in ts:
            return t
    return "Other"
