"""The printing a player picked for a card, and that printing's image.

Moxfield, Archidekt and MTGA write the printing after the name: "1 Sol Ring (C21) 263", a set code and a collector
number. The card list has one image per card (Scryfall's default printing), so a deck that names its printings shows
those instead. Each printing is looked up once with Scryfall's /cards/collection (75 a request, never a search) and kept
in data/cache/printings.json for good, with its artist (for the credit beside an art crop; a printing kept before the
artist was is asked once more). A printing Scryfall doesn't know, or one that belongs to another card, keeps the card's
usual art; so does every card while Scryfall can't be reached.
"""
import json
import os
import re
import threading

from . import net

PATH = os.path.join(net.CACHE, "printings.json")
COLLECTION = "https://api.scryfall.com/cards/collection"
BATCH = 75  # Scryfall's limit for one request
THROTTLE = "api.scryfall.com/cards/collection"  # its own slot in net._MIN_GAP: 2 requests a second at most
SET = re.compile(r"^[A-Za-z0-9]{2,6}$")
NUMBER = re.compile(r"^[^\s()\[\]*#^]{1,12}$")  # 263, 263s, C21-263, 1★
SUFFIX = re.compile(r"\s+\(([A-Za-z0-9]{2,6})\)\s+([^\s()\[\]*#^]{1,12})$")

_lock = threading.Lock()
_missed = set()  # asked this run and not found: asked again only after a restart


def make(set_code, number):
    """A printing from a set code and a collector number, or None when either isn't one."""
    set_code, number = str(set_code or "").strip(), str(number or "").strip()
    if not SET.match(set_code) or not NUMBER.match(number):
        return None
    return {"set": set_code.upper(), "number": number}


def split(text):
    """'Sol Ring (C21) 263' -> ('Sol Ring', {'set': 'C21', 'number': '263'}). Without both a set and a number there is
    no printing to keep: (text, None)."""
    m = SUFFIX.search(text or "")
    if not m:
        return text, None
    return text[:m.start()].strip(), make(m.group(1), m.group(2))


def written(p):
    """The printing as the lists write it after the name: ' (C21) 263'."""
    return " (%s) %s" % (p["set"], p["number"]) if p else ""


def key(p):
    return "%s/%s" % (p["set"].lower(), p["number"].lower())


def _oracle(c):
    return c.get("oracle_id") or (c.get("card_faces") or [{}])[0].get("oracle_id")


def _image(c):
    uris = c.get("image_uris") or (c.get("card_faces") or [{}])[0].get("image_uris") or {}
    return net.card_image(uris)


def _artist(c):
    return (c.get("card_faces") or [c])[0].get("artist") or c.get("artist")  # the front face's, as its image


def _load():
    try:
        with open(PATH, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _fetch(keys):
    """Ask Scryfall for these printings: {key: {oracle_id, image, artist}} for the ones it knows."""
    found = {}
    for i in range(0, len(keys), BATCH):
        net._throttle(THROTTLE)
        ask = [{"set": k.split("/", 1)[0], "collector_number": k.split("/", 1)[1]} for k in keys[i:i + BATCH]]
        got = net.post_json(COLLECTION, {"identifiers": ask})
        if not isinstance(got, dict) or not isinstance(got.get("data"), list):
            raise RuntimeError("Scryfall didn't answer")
        for c in got["data"]:
            k = "%s/%s" % (str(c.get("set") or "").lower(), str(c.get("collector_number") or "").lower())
            if _oracle(c) and _image(c):
                found[k] = {"oracle_id": _oracle(c), "image": _image(c), "artist": _artist(c)}
    return found


def images(chosen, fetch=True):
    """[(card, printing)] -> {card name: the image of that printing}. A card whose printing isn't known (or is another
    card's) is left out, and shows its usual art. With fetch=False only printings looked up before are used."""
    return {name: hit["image"] for name, hit in picked(chosen, fetch).items()}


def picked(chosen, fetch=True):
    """As images(), with the artist: {card name: {image, artist}} (artist None when it isn't known yet)."""
    chosen = [(c, p) for c, p in chosen if c and p]
    if not chosen:
        return {}
    cache = _load()
    todo = sorted({key(p) for _, p in chosen} - {k for k, v in cache.items() if "artist" in v} - _missed)
    if fetch and todo:
        try:
            found = _fetch(todo)
        except Exception:  # Scryfall down or slow: the usual art for now, asked again next time
            found = None
        if found is not None:
            with _lock:  # one writer at a time; the lookup itself runs outside the lock
                _missed.update(k for k in todo if k not in found)
                if found:
                    cache = dict(_load(), **found)
                    net.write_atomic(PATH, json.dumps(cache))
    out = {}
    for card, p in chosen:
        hit = cache.get(key(p))
        if hit and hit.get("oracle_id") == card.get("oracle_id") and hit.get("image"):
            out[card["name"]] = {"image": hit["image"], "artist": hit.get("artist")}
    return out
