"""Evaluate the analysers against dataset.jsonl.
    python run_eval.py            # rules only
    LLM_BASE_URL=... LLM_API_KEY=... LLM_MODEL=... python run_eval.py   # rules + that LLM
Writes report.md. Run from the eval/ directory."""
import json, os, sys, time
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from app.analyzer import analyze_rules, analyze_llm, llm_configured, PRIORITIES, CATEGORIES, SENTIMENTS  # noqa: E402

rows = [json.loads(l) for l in open(os.path.join(os.path.dirname(__file__), "dataset.jsonl"))]
FIELDS = ["category", "priority", "sentiment"]


PAUSE = float(os.getenv("EVAL_SLEEP", "0"))


def run(fn, pause=0.0):
    out = []
    for r in rows:
        for attempt in range(3):  # retry rate limits (429) with backoff
            try:
                out.append(fn(r["title"], r["description"]))
                break
            except Exception as e:
                if "429" in str(e) and attempt < 2:
                    time.sleep(10 * (attempt + 1))
                    continue
                print("failed:", r["title"], type(e).__name__, str(e)[:80], file=sys.stderr)
                out.append(None)
                break
        time.sleep(pause)
    return out


def score(preds):
    ok = [(r, p) for r, p in zip(rows, preds) if p]
    res = {"n": len(ok), "failed": len(rows) - len(ok)}
    for f in FIELDS:
        res[f] = sum(p[f] == r[f] for r, p in ok) / max(1, len(ok))
    res["priority_within_1"] = sum(abs(PRIORITIES.index(p["priority"]) - PRIORITIES.index(r["priority"])) <= 1 for r, p in ok) / max(1, len(ok))
    crit = [(r, p) for r, p in ok if r["priority"] == "Critical"]
    res["critical_recall"] = sum(p["priority"] == "Critical" for _, p in crit) / max(1, len(crit))
    res["critical_n"] = len(crit)
    return res


def confusion(preds, field, labels):
    c = Counter((r[field], p[field]) for r, p in zip(rows, preds) if p)
    head = "| true \\ pred | " + " | ".join(labels) + " |\n|---|" + "---|" * len(labels) + "\n"
    return head + "".join(f"| **{t}** | " + " | ".join(str(c[(t, q)]) for q in labels) + " |\n" for t in labels)


systems = {"rules": run(analyze_rules)}
if llm_configured():
    name = os.getenv("LLM_MODEL") or os.getenv("ANTHROPIC_MODEL", "claude")
    systems[name] = run(analyze_llm, pause=float(os.getenv("EVAL_SLEEP", "2.5")))

md = [f"# Evaluation report\n\n{len(rows)} labelled tickets. Labels written by hand; see `dataset.jsonl`.\n"]
md.append("| system | category | priority | sentiment | priority ±1 level | Critical recall | failed calls |\n|---|---|---|---|---|---|---|")
scores = {k: score(v) for k, v in systems.items()}
for k, s in scores.items():
    md.append(f"| {k} | {s['category']:.0%} | {s['priority']:.0%} | {s['sentiment']:.0%} | {s['priority_within_1']:.0%} | {s['critical_recall']:.0%} ({s['critical_n']} cases) | {s['failed']} |")
for k, preds in systems.items():
    md.append(f"\n## {k}: priority confusion\n\n" + confusion(preds, "priority", PRIORITIES))
    md.append(f"\n## {k}: category confusion\n\n" + confusion(preds, "category", CATEGORIES))
    md.append(f"\n## {k}: misses\n")
    for r, p in zip(rows, preds):
        if p and any(p[f] != r[f] for f in FIELDS):
            diffs = ", ".join(f"{f}: {r[f]} -> {p[f]}" for f in FIELDS if p[f] != r[f])
            md.append(f"- **{r['title']}** ({diffs})")
open(os.path.join(os.path.dirname(__file__), "report.md"), "w").write("\n".join(md) + "\n")
print("\n".join(md[:8]))
