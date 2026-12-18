"""One structured-output Claude call with an on-disk cache, shared by the designer and Design mode.

call() sends a system prompt and user content (a string, or a list of content blocks such as an image plus text) to
Opus with a JSON schema, caches the answer under a hash of everything that shapes it, and reports usage and cost.
Failures raise ClaudeError with a message that is safe to show in the UI.

Two backends, same answers (so they share the cache):
  subscription  the logged-in `claude` CLI (Claude Code) in print mode: billed to the user's Claude plan. Default
                whenever the CLI is installed. ANTHROPIC_API_KEY is stripped from its environment, or the CLI would
                bill the API instead.
  api           the anthropic SDK with ANTHROPIC_API_KEY, adaptive thinking and server-side fallback.
Set PCB_CLAUDE_BACKEND=api or =subscription to choose explicitly.
"""
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import time

MODEL = "claude-opus-5-5"
EFFORT = "high"
PRICE_PER_MTOK = {"input": 4.00, "output": 20.00, "cache_read": 0.20, "cache_write": 5.00}
CLI = "claude"
CLI_TIMEOUT = 900  # seconds per call
API_ENV = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL")
USAGE_KEYS = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
_ready = None  # a successful cli_ready() check, kept so page loads don't spawn the CLI every time


class ClaudeError(Exception):
    """A Claude failure with a message that is safe and useful to show in the UI."""


def cache_path(cache_dir, system, schema, content):
    """String prompts hash exactly as the designer always did, so its existing cache entries stay valid."""
    body = content if isinstance(content, str) else json.dumps(content, sort_keys=True)
    key = hashlib.sha256((MODEL + EFFORT + system + json.dumps(schema, sort_keys=True) + body).encode()).hexdigest()
    return os.path.join(cache_dir, key[:32] + ".json")


def cost_usd(usage):
    return round((usage.get("input_tokens", 0) * PRICE_PER_MTOK["input"]
                  + usage.get("output_tokens", 0) * PRICE_PER_MTOK["output"]
                  + usage.get("cache_read_input_tokens", 0) * PRICE_PER_MTOK["cache_read"]
                  + usage.get("cache_creation_input_tokens", 0) * PRICE_PER_MTOK["cache_write"]) / 1e6, 4)


def call_meta(out):
    """The bookkeeping part of a call() result, for reports."""
    return {k: out.get(k) for k in ("usage", "cost_usd", "seconds", "cached", "model", "billing")}


def backend():
    """'subscription' (the logged-in claude CLI) or 'api'. PCB_CLAUDE_BACKEND wins; else the CLI if it's installed."""
    choice = os.environ.get("PCB_CLAUDE_BACKEND", "").strip().lower()
    if choice in ("api", "subscription"):
        return choice
    return "subscription" if shutil.which(CLI) else "api"


def cli_env():
    """The environment for the CLI, minus API credentials: with them set it would bill the API, not the plan."""
    return {k: v for k, v in os.environ.items() if k not in API_ENV}


def _run(args, stdin, env, timeout=CLI_TIMEOUT):
    with tempfile.TemporaryDirectory() as cwd:  # a neutral folder: no project CLAUDE.md or settings leak in
        p = subprocess.run(args, input=stdin, capture_output=True, text=True, env=env, cwd=cwd, timeout=timeout)
    return p.returncode, p.stdout, p.stderr


def cli_ready(runner=None):
    """(ok, reason): is the claude CLI installed and logged in? A success is remembered for the process."""
    global _ready
    if runner is None and _ready:
        return _ready
    try:
        code, out, err = (runner or (lambda a, s, e: _run(a, s, e, 30)))([CLI, "auth", "status"], "", cli_env())
    except FileNotFoundError:
        return False, "The claude CLI isn't installed. Install Claude Code, log in, then restart the app."
    except (OSError, subprocess.SubprocessError) as e:
        return False, "Couldn't check the claude CLI's login: %s" % e
    try:
        logged_in = json.loads(out).get("loggedIn")
    except ValueError:
        logged_in = False
    if not logged_in:
        return False, "The claude CLI isn't logged in: run `claude` in a terminal, log in, then restart the app."
    if runner is None:
        _ready = (True, None)
    return True, None


def cli_args(system, schema):
    return [CLI, "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
            "--json-schema", json.dumps(schema), "--model", MODEL, "--effort", EFFORT, "--tools", "",
            "--no-session-persistence", "--setting-sources", "", "--strict-mcp-config", "--system-prompt", system]


def _cli_failure(text):
    low = (text or "").lower()
    if "limit" in low and ("usage" in low or "reached" in low or "rate" in low):
        return ClaudeError("Your Claude plan's usage limit is reached. Try again when it resets.")
    if "/login" in low or "log in" in low or "not logged" in low or "invalid api key" in low or "authenticat" in low:
        return ClaudeError("The claude CLI isn't logged in: run `claude` in a terminal, log in, then try again.")
    return ClaudeError("Claude (via your subscription) failed: %s" % ((text or "no details").strip()[:300]))


def _call_cli(system, schema, content, runner=None, refusal_hint="", cutoff_hint=""):
    blocks = [{"type": "text", "text": content}] if isinstance(content, str) else content
    stdin = json.dumps({"type": "user", "message": {"role": "user", "content": blocks}}) + "\n"
    t0 = time.time()
    try:
        code, out, err = (runner or _run)(cli_args(system, schema), stdin, cli_env())
    except FileNotFoundError:
        raise ClaudeError("The claude CLI isn't installed. Install Claude Code and log in, or set "
                          "PCB_CLAUDE_BACKEND=api with an API key.")
    except subprocess.TimeoutExpired:
        raise ClaudeError("Claude took longer than 15 minutes, so the call was stopped. Try again.")
    result = None
    for line in (out or "").splitlines():
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        if isinstance(msg, dict) and msg.get("type") == "result":
            result = msg
    if result is None:
        raise _cli_failure(err or out or "the CLI exited with code %s" % code)
    if result.get("is_error") or result.get("subtype") not in (None, "success"):
        raise _cli_failure(result.get("result") or result.get("api_error_status") or result.get("subtype"))
    answer = result.get("structured_output")
    if answer is None:
        if result.get("stop_reason") == "refusal":
            raise ClaudeError(("Claude declined this request. " + refusal_hint).strip())
        if result.get("stop_reason") == "max_tokens":
            raise ClaudeError(("Claude's answer was cut off (too long). " + cutoff_hint).strip())
        try:
            answer = json.loads(result.get("result") or "")
        except ValueError:
            raise ClaudeError("Claude's answer wasn't valid JSON; try again.")
    usage = {k: (result.get("usage") or {}).get(k, 0) or 0 for k in USAGE_KEYS}
    return {"result": answer, "usage": usage, "cost_usd": 0.0, "list_usd": round(result.get("total_cost_usd") or 0, 4),
            "billing": "subscription", "seconds": round(time.time() - t0, 1), "model": MODEL}


def _save(path, cache_dir, out):
    os.makedirs(cache_dir, exist_ok=True)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f)
    os.replace(tmp, path)  # atomic: a crash never leaves a half-written cache entry


def call(system, schema, content, cache_dir, client=None, refusal_hint="", cutoff_hint="", runner=None):
    """One structured-output call. Returns {"result", "usage", "cost_usd", "seconds", "cached", "model", "billing"}.
    A client means the API; a runner (tests) or the subscription backend means the claude CLI."""
    path = cache_path(cache_dir, system, schema, content)
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                out = json.load(f)
            out["cached"] = True
            return out
        except (OSError, ValueError):
            pass  # unreadable cache entry: treat as a miss and overwrite it
    if client is None and (runner is not None or backend() == "subscription"):
        out = _call_cli(system, schema, content, runner, refusal_hint, cutoff_hint)
        _save(path, cache_dir, out)
        out["cached"] = False
        return out
    try:
        import anthropic
    except ImportError:  # a caller's own client still works; there are no SDK error types to translate then
        if client is None:
            raise ClaudeError("The anthropic SDK isn't installed: pip install anthropic (or pip install -e '.[design]').")
        anthropic = _NoSdk
    client = client or anthropic.Anthropic(max_retries=2)
    t0 = time.time()
    try:
        with client.beta.messages.stream(
                model=MODEL,
                max_tokens=64000,
                system=system,
                messages=[{"role": "user", "content": content}],
                thinking={"type": "adaptive"},
                output_config={"effort": EFFORT, "format": {"type": "json_schema", "schema": schema}},
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
        ) as stream:
            msg = stream.get_final_message()
    except anthropic.AuthenticationError:
        raise ClaudeError("Anthropic rejected the API key. Check ANTHROPIC_API_KEY in .env and restart the app.")
    except anthropic.PermissionDeniedError as e:
        raise ClaudeError("This API key can't use %s: %s" % (MODEL, e.message))
    except anthropic.RateLimitError:
        raise ClaudeError("Rate limited by the Anthropic API. Try again in a minute.")
    except anthropic.APIStatusError as e:
        raise ClaudeError("Anthropic API error %s: %s" % (e.status_code, e.message))
    except anthropic.APIConnectionError:
        raise ClaudeError("Couldn't reach the Anthropic API. Check the internet connection.")
    if msg.stop_reason == "refusal":
        raise ClaudeError(("Claude declined this request. " + refusal_hint).strip())
    if msg.stop_reason == "max_tokens":
        raise ClaudeError(("Claude's answer was cut off (too long). " + cutoff_hint).strip())
    result = parse_result(msg.content)
    if result is None:
        raise ClaudeError("Claude's answer wasn't valid JSON; try again.")
    u = msg.usage
    usage = {k: getattr(u, k, 0) or 0 for k in USAGE_KEYS}
    out = {"result": result, "usage": usage, "cost_usd": cost_usd(usage), "seconds": round(time.time() - t0, 1),
           "model": msg.model, "billing": "api"}
    _save(path, cache_dir, out)
    out["cached"] = False
    return out


class _NoSdk:
    """Stands in for the anthropic module's error types when the SDK isn't installed: none can be raised."""
    AuthenticationError = PermissionDeniedError = RateLimitError = APIStatusError = APIConnectionError = ()


def parse_result(content):
    """The JSON answer from a response's content blocks.

    After a server-side fallback the content holds the first model's partial text, a `fallback` block, then the
    fallback model's text: either a fresh answer or a continuation of the partial one. Try the text after the last
    fallback first, then everything joined."""
    blocks = list(content)
    last_fb = max((i for i, b in enumerate(blocks) if b.type == "fallback"), default=-1)
    after = "".join(b.text for b in blocks[last_fb + 1:] if b.type == "text")
    joined = "".join(b.text for b in blocks if b.type == "text")
    for text in (after, joined):
        try:
            return json.loads(text)
        except ValueError:
            continue
    return None
