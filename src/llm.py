"""Anthropic Messages API wrapper: every call logged to logs/llm_log.jsonl (model id returned
by the API, date, temperature, prompt hash, tokens, raw reply). Cached by (model, prompt hash,
input hash, run tag) so reruns are free and tables rebuild from the log."""
import json, os, time, hashlib, urllib.request, datetime, threading
KEY = os.environ.get("ANTHROPIC_API_KEY") or (open(os.path.expanduser("~/.pvb/key")).read().strip() if os.path.exists(os.path.expanduser("~/.pvb/key")) else "")  # never commit a key
LOG = "logs/llm_log.jsonl"
_lock = threading.Lock()
PRICES = json.load(open("src/prices.json"))  # USD per million tokens, input/output
NO_THINK = {"claude-haiku-5-5": {"type": "disabled"}, "claude-sonnet-5-5": {"type": "between_tools"}}  # reasoning off so prompt variants are comparable
def sha(s): return hashlib.sha256(s.encode()).hexdigest()
def _cache():
    c = {}
    if os.path.exists(LOG):
        for l in open(LOG):
            try: r = json.loads(l); c[r["cache_key"]] = r
            except Exception: pass
    return c
CACHE = _cache()
def spent():
    return sum(r.get("cost_usd", 0) for r in CACHE.values())
def call(model, content, run_tag, temperature=0.0, max_tokens=800, meta=None, cap=40.0, extra=None):
    """content: str or list of content blocks. Returns log record.
    extra: optional dict merged into the request body (tools, tool_choice, thinking, output_config);
    a run that uses it must carry its own run_tag, because the cache key does not include it."""
    ckey = sha(json.dumps([model, content if isinstance(content, str) else [b if b.get("type")!="image" else {"img": sha(b["source"]["data"])} for b in content], run_tag, temperature, max_tokens], sort_keys=True))
    if ckey in CACHE: return CACHE[ckey]
    if spent() > cap: raise RuntimeError(f"spend cap {cap} reached")
    body = {"model": model, "max_tokens": max_tokens, "messages": [{"role": "user", "content": content}]}
    if temperature is not None: body["temperature"] = temperature
    if model in NO_THINK: body["thinking"] = NO_THINK[model]
    if extra: body.update(extra)
    for attempt in range(6):
        try:
            req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=json.dumps(body).encode(),
                headers={"x-api-key": KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"})
            d = json.load(urllib.request.urlopen(req, timeout=120)); break
        except urllib.error.HTTPError as e:
            msg = e.read()[:400].decode("utf-8", "replace")
            if e.code == 400 and "temperature" in msg and "temperature" in body:
                body.pop("temperature"); temperature = None; continue
            if e.code in (429, 500, 529, 503): time.sleep(5 * (attempt + 1)); continue
            raise RuntimeError(f"HTTP {e.code}: {msg}")
        except Exception as e:
            time.sleep(5 * (attempt + 1))
    else: raise RuntimeError("API failed after retries")
    text = "".join(b.get("text", "") for b in d.get("content", []) if b.get("type") == "text")
    tool = [b.get("input") for b in d.get("content", []) if b.get("type") == "tool_use"]
    if tool: text = json.dumps(tool[0], ensure_ascii=False)  # schema-enforced output arrives as a tool call
    u = d.get("usage", {}); p = PRICES.get(model, PRICES.get(d.get("model"), [0, 0]))
    cost = (u.get("input_tokens", 0) * p[0] + u.get("output_tokens", 0) * p[1]) / 1e6
    rec = {"cache_key": ckey, "run_tag": run_tag, "model_requested": model, "model_returned": d.get("model"),
           "temperature": temperature, "max_tokens": max_tokens, "date_utc": datetime.datetime.utcnow().isoformat(timespec="seconds"),
           "input_tokens": u.get("input_tokens"), "output_tokens": u.get("output_tokens"), "cost_usd": round(cost, 6),
           "stop_reason": d.get("stop_reason"), "thinking_disabled": model in NO_THINK and not (extra or {}).get("thinking"), "reply": text, "meta": meta or {}}
    with _lock:
        with open(LOG, "a") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        CACHE[ckey] = rec
    return rec
def parse_json(text):
    t = text.strip()
    if "```" in t:
        t = t.split("```")[1]; t = t[4:] if t.startswith("json") else t
    i, j = t.find("{"), t.rfind("}")
    if i < 0 or j < 0: return None
    try: return json.loads(t[i:j+1])
    except Exception: return None
