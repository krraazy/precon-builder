"""Polite HTTP helpers with an on-disk cache.

Scryfall asks for a User-Agent + Accept header and <=10 req/s.
EDHREC's JSON is unofficial, so we cache aggressively and go slow.
"""
import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
CACHE = os.path.join(DATA, "cache")
DB_PATH = os.path.join(DATA, "precon.db")

HEADERS = {"User-Agent": "PreconBuilder/0.1 (personal project)", "Accept": "application/json"}

_last_hit = {}
_MIN_GAP = {"api.scryfall.com": 0.12, "json.edhrec.com": 0.5, "mtgjson.com": 0.1}


def _throttle(host):
    gap = _MIN_GAP.get(host, 0.2)
    wait = _last_hit.get(host, 0) + gap - time.time()
    if wait > 0:
        time.sleep(wait)
    _last_hit[host] = time.time()


def get_json(url, params=None, cache_days=7, retries=3):
    """GET a JSON URL. Returns None on 404/403. Cached under data/cache."""
    if params:
        url = url + "?" + urllib.parse.urlencode(params)
    key = hashlib.sha1(url.encode()).hexdigest()
    path = os.path.join(CACHE, key[:2], key + ".json")
    if cache_days and os.path.exists(path) and time.time() - os.path.getmtime(path) < cache_days * 86400:
        with open(path) as f:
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
        with open(path, "w") as f:
            json.dump(data, f)
    return data


def download(url, dest):
    _throttle(urllib.parse.urlparse(url).netloc)
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=600) as r, open(dest, "wb") as f:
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
