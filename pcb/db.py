import json
import sqlite3

from .net import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS cards (
    oracle_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    front_name TEXT,
    mana_cost TEXT,
    cmc REAL,
    type_line TEXT,
    oracle_text TEXT,
    power TEXT,
    toughness TEXT,
    colors TEXT,
    color_identity TEXT,
    keywords TEXT,
    produced_mana TEXT,
    legal_commander INTEGER,
    can_be_commander INTEGER,
    game_changer INTEGER,
    edhrec_rank INTEGER,
    price_usd REAL,
    rarity TEXT,
    released_at TEXT,
    set_code TEXT,
    image TEXT,
    scryfall_uri TEXT,
    reserved INTEGER,
    artist TEXT                    -- of the front face's image, for the art credit beside an art crop
);
CREATE INDEX IF NOT EXISTS cards_name ON cards(name);
CREATE INDEX IF NOT EXISTS cards_front ON cards(front_name);

CREATE TABLE IF NOT EXISTS card_tags (
    oracle_id TEXT,
    tag TEXT,
    PRIMARY KEY (oracle_id, tag)
);
CREATE INDEX IF NOT EXISTS card_tags_tag ON card_tags(tag);

CREATE TABLE IF NOT EXISTS precons (
    deck_id TEXT PRIMARY KEY,      -- MTGJSON fileName
    name TEXT,
    set_code TEXT,
    release_date TEXT,
    commanders TEXT,               -- json list (face + partner)
    display_commanders TEXT,       -- json list
    color_identity TEXT
);

CREATE TABLE IF NOT EXISTS precon_cards (
    deck_id TEXT,
    name TEXT,
    oracle_id TEXT,
    qty INTEGER,
    board TEXT,                    -- commander | main
    is_reprint INTEGER,            -- MTGJSON isReprint for the printing in the deck
    PRIMARY KEY (deck_id, name, board)
);
"""


def connect(path=DB_PATH):
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    cols = {r[1] for r in con.execute("PRAGMA table_info(cards)")}
    if "reserved" not in cols:  # migrate DBs built before the Reserved List flag existed
        con.execute("ALTER TABLE cards ADD COLUMN reserved INTEGER")
    return con


def add_artist(con):
    """The artist column, in a database about to be written (pcb/cardfeed.py's copy, scripts/fetch_cards.py). The shipped
    precon.db was built before it and is only read, so connect() leaves it alone: its cards have no artist."""
    if "artist" not in {r[1] for r in con.execute("PRAGMA table_info(cards)")}:
        con.execute("ALTER TABLE cards ADD COLUMN artist TEXT")


def row_to_card(row):
    if row is None:
        return None
    c = dict(row)
    for k in ("colors", "keywords", "produced_mana"):
        c[k] = json.loads(c[k]) if c.get(k) else []
    return c
