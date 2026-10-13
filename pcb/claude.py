"""One structured-output Claude call with an on-disk cache, shared by the designer and Design mode.

call() sends a system prompt and user content (a string, or a list of content blocks such as an image plus text) to
Opus with adaptive thinking and a JSON schema. It survives a server-side model fallback, caches the answer under a
hash of everything that shapes it, and reports usage and cost. Failures raise ClaudeError with a message that is safe
to show in the UI.
"""
import hashlib
import json
import os
import time

MODEL = "claude-opus-5-5"
EFFORT = "high"
PRICE_PER_MTOK = {"input": 4.00, "output": 20.00, "cache_read": 0.20, "cache_write": 5.00}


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
    return {k: out.get(k) for k in ("usage", "cost_usd", "seconds", "cached", "model")}


def call(system, schema, content, cache_dir, client=None, refusal_hint="", cutoff_hint=""):
    """One structured-output call. Returns {"result", "usage", "cost_usd", "seconds", "cached", "model"}."""
    path = cache_path(cache_dir, system, schema, content)
    if os.path.exists(path):
        try:
            with open(path) as f:
                out = json.load(f)
            out["cached"] = True
            return out
        except (OSError, ValueError):
            pass  # unreadable cache entry: treat as a miss and overwrite it
    import anthropic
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
    usage = {k: getattr(u, k, 0) or 0 for k in ("input_tokens", "output_tokens", "cache_read_input_tokens",
                                                 "cache_creation_input_tokens")}
    out = {"result": result, "usage": usage, "cost_usd": cost_usd(usage), "seconds": round(time.time() - t0, 1),
           "model": msg.model}
    os.makedirs(cache_dir, exist_ok=True)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w") as f:
        json.dump(out, f)
    os.replace(tmp, path)  # atomic: a crash never leaves a half-written cache entry
    out["cached"] = False
    return out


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
