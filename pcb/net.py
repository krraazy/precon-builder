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

_last_hit = {}
_MIN_GAP = {"api.scryfall.com": 0.12, "json.edhrec.com": 0.5, "mtgjson.com": 0.1}


def _throttle(host):
    gap = _MIN_GAP.get(host, 0.2)
    wait = _last_hit.get(host, 0) + gap - time.time()
    if wait > 0:
        time.sleep(wait)
    _last_hit[host] = time.time()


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
        with open(path, encoding="utf-8") as f:
            return json.load(f)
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
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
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
    if urllib.parse.urlparse(url).netloc != IMG_HOST:
        raise ValueError("images are only proxied from " + IMG_HOST)
    path = os.path.join(IMG_CACHE, hashlib.sha1(url.encode()).hexdigest() + ".jpg")
    if os.path.exists(path):
        with open(path, "rb") as f:
            return f.read()
    req = urllib.request.Request(url, headers={"User-Agent": HEADERS["User-Agent"]})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
    os.makedirs(IMG_CACHE, exist_ok=True)
    tmp = path + ".%d.tmp" % threading.get_ident()
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)
    return data
