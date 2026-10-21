#!/usr/bin/env python3
"""A shallow, sparse checkout of Forge's card scripts for the playtest's reader (pcb/forgeread.py; spec
docs/superpowers/specs/2026-10-21-forge-reader-design.md section 6).

Fetches forge-gui/res/cardsfolder and forge-gui/res/tokenscripts from github.com/Card-Forge/forge into
data/raw/forge/repo (gitignored) at the commit data/forge_pin.json names. The files are untrusted data: nothing here
or anywhere in the project runs them; the reader opens them as text. Forge is GPL-3.0, so the checkout and whatever
is derived from it stay under data/raw and data/cache and are never committed; the pin (a commit sha) is.

    python3 scripts/fetch_forge.py            # the pinned commit (idempotent; re-checks out when the tree differs)
    python3 scripts/fetch_forge.py --refresh  # move the pin to the remote's master head, then fetch it
"""
import argparse
import datetime
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pcb import forgeread  # noqa: E402

REMOTE = "https://github.com/Card-Forge/forge.git"
PATHS = [forgeread.CARDS_DIR, forgeread.TOKENS_DIR]


def git(root, *args, check=True):
    return subprocess.run(["git", "-C", root] + list(args), check=check, text=True, capture_output=True)


def head_of(remote, branch="master"):
    out = subprocess.run(["git", "ls-remote", remote, "refs/heads/" + branch], check=True, text=True,
                         capture_output=True).stdout
    sha = out.split()[0] if out.strip() else None
    if not sha:
        raise SystemExit("no %s on %s" % (branch, remote))
    return sha


def write_pin(path, remote, commit):
    pin = {"remote": remote, "commit": commit, "fetched": datetime.date.today().isoformat(), "paths": PATHS}
    with open(path, "w") as f:
        json.dump(pin, f, indent=2)
        f.write("\n")
    return pin


def fetch(root, remote, commit, say=print):
    """Clone (sparse, blobless, depth 1) or reuse the repo at root, then check out commit with only PATHS."""
    if not os.path.isdir(os.path.join(root, ".git")):
        os.makedirs(os.path.dirname(root), exist_ok=True)
        say("cloning %s (sparse, blobless) into %s" % (remote, root))
        subprocess.run(["git", "clone", "--depth", "1", "--filter=blob:none", "--sparse", "--no-checkout", remote,
                        root], check=True, text=True, capture_output=True)
    git(root, "sparse-checkout", "set", *PATHS)
    here = git(root, "rev-parse", "HEAD", check=False).stdout.strip()
    if here != commit:
        say("fetching %s" % commit)
        git(root, "fetch", "--depth", "1", "origin", commit)
    git(root, "checkout", "--detach", commit)
    for p in PATHS:
        if not os.path.isdir(os.path.join(root, p)):
            raise SystemExit("missing %s after checkout" % p)
    return git(root, "rev-parse", "HEAD").stdout.strip()


def main(argv=None):
    ap = argparse.ArgumentParser(description="Fetch Forge's card scripts at the pinned commit.")
    ap.add_argument("--refresh", action="store_true", help="move the pin to the remote's master head first")
    ap.add_argument("--remote", default=None, help="override the pin's remote")
    ap.add_argument("--root", default=forgeread.ROOT)
    ap.add_argument("--pin", default=forgeread.PIN_PATH)
    a = ap.parse_args(argv)
    pin = json.load(open(a.pin)) if os.path.exists(a.pin) else {"remote": REMOTE, "commit": None}
    remote = a.remote or pin.get("remote") or REMOTE
    commit = pin.get("commit")
    if a.refresh or not commit:
        commit = head_of(remote)
        pin = write_pin(a.pin, remote, commit)
        print("pin -> %s (%s)" % (commit, pin["fetched"]))
    got = fetch(a.root, remote, commit)
    with forgeread_root(a.root):
        idx = forgeread.build_index(a.root)
    print("checked out %s: %d card scripts, %d token scripts under %s" % (got, len(idx["cards"]), len(idx["tokens"]),
                                                                           a.root))
    if os.path.realpath(a.root) == os.path.realpath(forgeread.ROOT):
        forgeread.index(reload=True)
        print("index cached at %s" % forgeread.INDEX_PATH)
    return 0


class forgeread_root:
    """Point forgeread.ROOT at another root for the duration (the --root option)."""

    def __init__(self, root):
        self.root, self.old = root, forgeread.ROOT

    def __enter__(self):
        forgeread.ROOT = self.root

    def __exit__(self, *a):
        forgeread.ROOT = self.old
        return False


if __name__ == "__main__":
    sys.exit(main())
