#!/usr/bin/env python3
"""What does a marketing task cost on different AI models?

Prices come live from https://openrouter.ai/api/v1/models (no API key). If the network is closed, data/prices.json is used.
The date of the prices is always printed. Standard library only.

  python3 scripts/calc.py --task article --runs 100
  python3 scripts/calc.py --input 300 --output 500 --runs 200 --models "claude,gpt"
  python3 scripts/calc.py --words --input 1500 --output 1000 --runs 20 --json
"""
import argparse
import datetime as dt
import json
import re
import sys
import urllib.request
from pathlib import Path

API = "https://openrouter.ai/api/v1/models"
SAVED = Path(__file__).resolve().parent.parent / "data/prices.json"
TOKENS_PER_WORD = 1.3
# (what it is, input tokens, output tokens, runs a month). The sizes are estimates.
TASKS = {
    "article": ("Write a 1,000-word article", 2000, 1500, 20),
    "meta": ("Write meta descriptions", 800, 60, 100),
    "product": ("Rewrite a product page", 1500, 1200, 20),
    "answers": ("Check AI answers (15 questions, 5 times a week)", 300, 700, 300),
}
PROVIDERS = {"openai": "OpenAI", "anthropic": "Anthropic", "google": "Google", "x-ai": "xAI",
             "mistralai": "Mistral", "deepseek": "DeepSeek", "meta-llama": "Meta", "qwen": "Qwen"}
DEFAULT = ["openai", "anthropic", "google", "x-ai", "mistralai", "deepseek"]
ALIASES = {"gpt": "openai", "chatgpt": "openai", "claude": "anthropic", "gemini": "google", "grok": "x-ai", "mistral": "mistralai",
           "llama": "meta-llama", "meta": "meta-llama", "xai": "x-ai"}
SPECIAL = re.compile(r"guard|safety|cyber", re.I)  # special-purpose models are never picked by default


def clean(models):
    """OpenRouter's answer -> rows with prices per 1M tokens, newest first. Text models of the main providers only."""
    rows = []
    for m in models:
        provider = m["id"].split("/")[0]
        price, arch = m.get("pricing") or {}, m.get("architecture") or {}
        try:
            pin, pout = float(price.get("prompt", 0)) * 1e6, float(price.get("completion", 0)) * 1e6
        except (TypeError, ValueError):
            continue
        if provider not in PROVIDERS or ":" in m["id"] or pin < 0 or pout <= 0 or (arch.get("output_modalities") or ["text"]) != ["text"]:
            continue
        day = dt.datetime.fromtimestamp(m.get("created") or 0, dt.timezone.utc).date().isoformat()
        rows.append({"id": m["id"], "name": m["name"].split(": ", 1)[-1], "provider": provider,
                     "input_per_m": round(pin, 6), "output_per_m": round(pout, 6), "released": day})
    return sorted(rows, key=lambda r: r["released"], reverse=True)


def load(offline=False):
    """(rows, date, "live" or "saved")"""
    if not offline:
        try:
            req = urllib.request.Request(API, headers={"User-Agent": "ai-model-pricing-calculator"})
            with urllib.request.urlopen(req, timeout=20) as r:
                rows = clean(json.load(r)["data"])
            if rows:
                return rows, dt.datetime.now(dt.timezone.utc).date().isoformat(), "live"
        except Exception as e:  # closed network, timeout, a changed answer: the saved prices still work
            print(f"Live prices are not available ({e.__class__.__name__}), using saved ones.", file=sys.stderr)
    d = json.loads(SAVED.read_text(encoding="utf-8"))
    return d["rows"], d["updated"], "saved"


def newest(rows, provider):
    """The provider's newest model; of several released on one day, the cheapest."""
    own = [r for r in rows if r["provider"] == provider and not SPECIAL.search(r["name"])]
    if not own:
        return []
    day = max(r["released"] for r in own)
    return [min((r for r in own if r["released"] == day), key=lambda r: r["output_per_m"])]


def save_prices(path=SAVED):
    """Refresh the saved copy (run every day by .github/workflows/update-prices.yml). A failed or odd answer never replaces it."""
    rows, day, kind = load()
    if kind != "live":
        sys.exit("Live prices are not available, the saved copy was not changed.")
    old = json.loads(path.read_text(encoding="utf-8"))["rows"] if path.is_file() else []
    missing = [p for p in DEFAULT if not newest(rows, p)]
    if missing or len(rows) < len(old) / 2:
        sys.exit(f"The answer looks incomplete ({len(rows)} models, was {len(old)}; no models from: {missing or 'none'}). The saved copy was not changed.")
    path.write_text(json.dumps({"updated": day, "source": API, "rows": rows}, indent=1) + "\n", encoding="utf-8")
    print(f"Saved {len(rows)} models, {day}")


def pick(rows, wanted=None):
    """wanted: names or parts of names ("claude", "sonnet 5.6"). A provider or family name alone gives its newest model."""
    if not wanted:
        return [r for p in DEFAULT for r in newest(rows, p)], []
    out, missing = [], []
    for w in wanted:
        key = w.strip().lower()
        if not key:
            continue
        provider = ALIASES.get(key, key)
        if provider in PROVIDERS:
            found = newest(rows, provider)
        else:
            norm = lambda s: re.sub(r"[^a-z0-9.]+", " ", s.lower()).strip()
            exact = [r for r in rows if norm(key) in (norm(r["name"]), norm(r["id"]), norm(r["id"].split("/")[-1]))]
            found = exact or [r for r in rows if norm(key) in norm(r["name"]) or norm(key) in norm(r["id"])][:5]
        if not found:
            missing.append(w.strip())
        out += [r for r in found if r not in out]
    return out, missing


def cost(row, tokens_in, tokens_out, runs=1):
    return (tokens_in * row["input_per_m"] + tokens_out * row["output_per_m"]) / 1_000_000 * runs


def usd(v):
    return "less than $0.01" if 0 < v < 0.01 else f"${v:,.2f}"


def main(argv=None):
    ap = argparse.ArgumentParser(description="What a marketing task costs on different AI models.")
    ap.add_argument("--task", choices=TASKS, help="ready task sizes (estimates)")
    ap.add_argument("--input", type=float, help="input tokens per run")
    ap.add_argument("--output", type=float, help="output tokens per run")
    ap.add_argument("--runs", type=int, help="number of runs")
    ap.add_argument("--words", action="store_true", help="--input and --output are words (1,000 words = 1,300 tokens)")
    ap.add_argument("--models", help="comma-separated names, for example: claude,gpt,gemini")
    ap.add_argument("--offline", action="store_true", help="use the saved prices")
    ap.add_argument("--json", action="store_true", help="print JSON")
    ap.add_argument("--save", action="store_true", help="refresh data/prices.json from OpenRouter and stop")
    a = ap.parse_args(argv)
    if a.save:
        return save_prices()
    if not a.task and (a.input is None or a.output is None):
        ap.error("give --task, or both --input and --output")
    name, tin, tout, runs = TASKS.get(a.task, ("Custom task", 0, 0, 1))
    k = TOKENS_PER_WORD if a.words else 1
    tin = tin if a.input is None else round(a.input * k)
    tout = tout if a.output is None else round(a.output * k)
    runs = runs if a.runs is None else a.runs
    if min(tin, tout, runs) < 0:
        ap.error("tokens and runs cannot be negative")
    rows, day, kind = load(a.offline)
    chosen, missing = pick(rows, a.models.split(",") if a.models else None)
    if missing:
        print(f"Not found: {', '.join(missing)}", file=sys.stderr)
    if not chosen:
        sys.exit("No models to compare.")
    res = sorted(({**r, "one_run": cost(r, tin, tout), "total": cost(r, tin, tout, runs)} for r in chosen), key=lambda r: r["one_run"])
    if a.json:
        print(json.dumps({"task": name, "input_tokens": tin, "output_tokens": tout, "runs": runs, "prices_date": day, "prices": kind,
                          "source": API, "models": res, "not_found": missing}, indent=1))
        return
    print(f"{name}: {tin:,} input and {tout:,} output tokens per run, {runs:,} runs\n")
    print("| Model | One run | All runs | Input / 1M | Output / 1M |\n|---|---:|---:|---:|---:|")
    for r in res:
        print(f"| {r['name']} | {usd(r['one_run'])} | {usd(r['total'])} | ${r['input_per_m']:g} | ${r['output_per_m']:g} |")
    print(f"\nPrices: OpenRouter, {day}" + (" (saved copy, may be out of date)" if kind == "saved" else ""))


if __name__ == "__main__":
    main()
