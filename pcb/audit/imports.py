"""A pasted list, an uploaded file or a deck link -> (the deck's name or None, decklist text for names.read)."""
import csv
import io
import re

from .. import net, printings

ARCHIDEKT = "https://archidekt.com/api/decks/%s/"  # public decks; undocumented, so every field is read with care
MAX_CHARS = 60000


def _lists(lead, rest):
    """[(count, name, printing or None)] -> decklist text, each printing written after its name."""
    def rows(cards):
        return ["%d %s%s" % (n, name, printings.written(p)) for n, name, p in cards]
    return "\n".join((["Commander"] + rows(lead) + ["", "Deck"] if lead else []) + rows(rest))


def _archidekt(deck_id):
    try:
        d = net.get_json(ARCHIDEKT % deck_id, cache_days=0)
    except (OSError, RuntimeError, ValueError):
        raise ValueError("Archidekt isn't answering right now. Export the deck as text there and paste it here.")
    if not d or not d.get("cards"):
        raise ValueError("I can't open that Archidekt deck. Is it public? You can also export it as text and paste it.")
    cats = {c.get("name"): c for c in d.get("categories") or []}
    lead, rest = [], []
    for c in d["cards"]:
        card = c.get("card") if isinstance(c.get("card"), dict) else {}
        oracle, edition = card.get("oracleCard"), card.get("edition")
        name = oracle.get("name") if isinstance(oracle, dict) else None
        mine = c.get("categories") or []
        if not name or c.get("deletedAt") or mine and not cats.get(mine[0], {}).get("includedInDeck", True):
            continue
        chosen = printings.make(edition.get("editioncode") if isinstance(edition, dict) else None,
                                card.get("collectorNumber"))
        (lead if mine[:1] == ["Commander"] else rest).append((int(c.get("quantity") or 1), name, chosen))
    return d.get("name"), _lists(lead, rest)


def _csv(text):
    """Moxfield's and Archidekt's CSV exports: a count and a name column, maybe categories, maybe the printing (a set
    code and a collector number)."""
    rows = list(csv.DictReader(io.StringIO(text)))
    cols = {(k or "").strip().lower(): k for k in (rows[0] if rows else {})}
    name, count = cols.get("name") or cols.get("card name"), cols.get("count") or cols.get("quantity") or cols.get("qty")
    set_col = next((cols[k] for k in ("edition code", "set code", "edition", "set") if k in cols), None)
    number_col = next((cols[k] for k in ("collector number", "collector_number", "number") if k in cols), None)
    if not name or not count:
        return None
    lead, rest = [], []
    for r in rows:
        if (r.get(name) or "").strip():
            job = (r.get(cols.get("categories") or cols.get("category") or "") or "").split(",")[0].strip()
            if job.lower() in ("maybeboard", "sideboard"):
                continue
            n = re.sub(r"\D", "", r.get(count) or "") or "1"
            chosen = printings.make(r.get(set_col), r.get(number_col)) if set_col and number_col else None
            (lead if job.lower().startswith("commander") else rest).append((int(n), r[name].strip(), chosen))
    return _lists(lead, rest)


def read(text):
    text = (text or "").strip() if isinstance(text, str) else ""
    if not text:
        raise ValueError("Paste a decklist, choose a file, or give a link to an Archidekt deck.")
    if len(text) > MAX_CHARS or text.count("\n") > 600:
        raise ValueError("That list is too long for one Commander deck.")
    if "\n" not in text and re.match(r"(https?://)?[\w.-]+\.\w{2,}/\S*$", text):
        m = re.match(r"(?:https?://)?(?:www\.)?archidekt\.com/(?:api/)?decks/(\d+)", text, re.I)
        if m:
            return _archidekt(m.group(1))
        if re.match(r"(https?://)?(www\.)?moxfield\.com/", text, re.I):
            raise ValueError("Moxfield doesn't let other apps open its links. On Moxfield, choose Export, copy the text, "
                             "and paste it here.")
        raise ValueError("I can open Archidekt links. For any other site, export the deck as text and paste it here.")
    head = text.split("\n", 1)[0].lower()
    if "," in head and "name" in head:
        return None, _csv(text) or text
    return None, text
