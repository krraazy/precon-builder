"""Polite HTTP helpers with an on-disk cache.

Scryfall asks for a User-Agent + Accept header and <=10 req/s.
EDHREC's JSON is unofficial, so we cache aggressively and go slow.
"""
import hashlib
import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
CACHE = os.path.join(DATA, "cache")
DB_PATH = os.path.join(DATA, "precon.db")
IMG_CACHE = os.path.join(CACHE, "img")
IMG_HOST = "cards.scryfall.io"

HEADERS = {"User-Agent": "PreconBuilder/0.1 (personal project)", "Accept": "application/json"}

IMG_MAX = 8 * 1024 * 1024  # bytes; Scryfall's largest card image (png) is about 2 MB

# Scryfall's image change (its blog, 2026-10-14, "New WebP images + JPEG Deprecations"): from 2027-01-01 the JPEG
# small, large, border_crop and art_crop are gone, each replaced by a WebP (thumb, display, crop, art). The `normal`
# JPEG stays, as the only JPEG, under the new key `jpeg` (the same file, under normal/).

_next_slot = {}  # host -> the earliest time its next request may start
_slot_lock = threading.Lock()
_MIN_GAP = {"api.scryfall.com": 0.12, "json.edhrec.com": 0.5, "mtgjson.com": 0.1,
            "api.scryfall.com/cards/collection": 0.5}  # Scryfall's own limit for that one


def _throttle(host):
    """Space requests to one host by its gap, across threads: each caller books the next free slot under the lock
    and sleeps outside it."""
    gap = _MIN_GAP.get(host, 0.2)
    with _slot_lock:
        now = time.time()
        start = max(now, _next_slot.get(host, 0))
        _next_slot[host] = start + gap
    if start > now:
        time.sleep(start - now)


def write_atomic(path, data):
    """Write bytes or text to path so a reader never sees half a file (temp file beside it, then rename)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.%d.%d.tmp" % (path, os.getpid(), threading.get_ident())
    try:
        if isinstance(data, bytes):
            with open(tmp, "wb") as f:
                f.write(data)
        else:
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(data)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # the 3xx then surfaces as an HTTPError


_IMG_OPENER = urllib.request.build_opener(_NoRedirect)


def cache_file(url):
    """Where get_json caches a URL (query string included)."""
    key = hashlib.sha1(url.encode()).hexdigest()
    return os.path.join(CACHE, key[:2], key + ".json")


def cached_at(url):
    """Date (YYYY-MM-DD) the cached copy of a get_json URL was fetched, or None if it isn't cached."""
    path = cache_file(url)
    if not os.path.exists(path):
        return None
    return time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(path)))


def get_json(url, params=None, cache_days=7, retries=3):
    """GET a JSON URL. Returns None on 404/403. Cached under data/cache."""
    if params:
        url = url + "?" + urllib.parse.urlencode(params)
    path = cache_file(url)
    if cache_days and os.path.exists(path) and time.time() - os.path.getmtime(path) < cache_days * 86400:
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except ValueError:
            pass  # a damaged cache file (an older version could leave one half-written): fetch it again
    host = urllib.parse.urlparse(url).netloc
    for attempt in range(retries):
        _throttle(host)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=60) as r:
                data = json.loads(r.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                return None
            if e.code == 429 and host == "api.scryfall.com":  # it blocks apps that keep asking
                raise RuntimeError("Scryfall asked this app to slow down. Try again in a minute.")
            if e.code == 429 or e.code >= 500:
                time.sleep(2 ** attempt * 2)
                continue
            raise
        except urllib.error.URLError:
            time.sleep(2 ** attempt)
    else:
        raise RuntimeError("failed to fetch " + url)
    if cache_days:
        write_atomic(path, json.dumps(data))
    return data


def download(url, dest):
    _throttle(urllib.parse.urlparse(url).netloc)
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
    return dest


def post_json(url, payload, retries=3):
    """POST JSON, uncached (used for Commander Spellbook combo checks)."""
    body = json.dumps(payload).encode()
    headers = dict(HEADERS, **{"Content-Type": "application/json"})
    for attempt in range(retries):
        _throttle(urllib.parse.urlparse(url).netloc)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=headers), timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError):
            time.sleep(2 ** attempt)
    return None


def cached_image(url):
    """Bytes of a Scryfall card image, cached on disk (the CDN can take seconds per card when cold)."""
    try:
        u = urllib.parse.urlparse(url)
        ok = u.scheme == "https" and u.netloc == IMG_HOST  # netloc: no port, no user@ form
    except ValueError:
        ok = False
    if not ok:
        raise ValueError("images are only proxied from https://" + IMG_HOST)
    path = os.path.join(IMG_CACHE, hashlib.sha1(url.encode()).hexdigest() + ".jpg")
    if os.path.exists(path):
        with open(path, "rb") as f:
            return f.read()
    req = urllib.request.Request(url, headers={"User-Agent": HEADERS["User-Agent"]})
    with _IMG_OPENER.open(req, timeout=30) as r:  # redirects aren't followed: only IMG_HOST is ever asked
        data = r.read(IMG_MAX + 1)
        kind = r.headers.get_content_type()
    if len(data) > IMG_MAX:
        raise ValueError("that image is too large")
    if not kind.startswith("image/"):
        raise ValueError("that isn't an image")
    write_atomic(path, data)
    return data


def card_image(uris):
    """A card's picture from its Scryfall image_uris: the `normal` JPEG, which Scryfall is renaming `jpeg`."""
    return uris.get("normal") or uris.get("jpeg")


def art_image(image):
    """The art alone, for a card picture: Scryfall's `art` WebP of the same printing and face, which replaces the
    art_crop JPEG. It sits beside the picture: art/ for normal/, .webp for .jpg, the same version (?n, the time of
    the image's last update), so a new scan is a new address."""
    path, mark, version = (image or "").partition("?")
    if "/normal/" not in path or not path.endswith(".jpg") or urllib.parse.urlparse(path).netloc != IMG_HOST:
        return None
    return path.replace("/normal/", "/art/", 1)[:-len(".jpg")] + ".webp" + mark + version


def image_type(data):
    """The content type of an image's bytes: Scryfall sends WebP for most sizes now, a JPEG for `normal`."""
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    return "image/jpeg"
