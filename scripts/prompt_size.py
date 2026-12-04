"""Where the prompt's words go, per model call, from runs' logs (prompt_parts). Read-only. Owner decision 2026-12-03:
the instructions have a strict cap (interpret.INSTRUCTION_WORDS, tested); the shortlist is measured here, per run, and
flagged when its 90th percentile passes interpret.SHORTLIST_FLAG_90TH.

    python scripts/prompt_size.py logs/stage4/haiku_step52 logs/conversations/haiku_step52a

Instructions = the system prompt as sent. Shortlist = what the model chooses from (measures, terms, schools, groups,
rows, sets, outside, explanations). Conversation and question are counted apart."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from path.interpret import SHORTLIST_FLAG_90TH

SHORT = ("measures", "terms", "schools", "groups", "rows", "sets", "outside", "explain")


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * len(xs)))] if xs else None


def calls(folder):
    out = []
    for line in (Path(folder) / "questions.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        p = r.get("prompt_parts") or {}
        if p:
            out.append(dict(instr=p.get("instructions", 0), short=sum(p.get(k, 0) for k in SHORT),
                            convo=p.get("conversation", 0) + p.get("question", 0), tin=r.get("tokens_in") or 0,
                            cost=r.get("cost_usd") or 0, secs=r.get("model_seconds") or 0))
    return out


def summary(folder):
    rows = calls(folder)
    s = {k: (pct([r[k] for r in rows], .5), pct([r[k] for r in rows], .9)) for k in ("instr", "short", "convo", "tin", "cost", "secs")}
    return dict(n=len(rows), flagged=s["short"][1] is not None and s["short"][1] > SHORTLIST_FLAG_90TH, **s)


if __name__ == "__main__":
    for f in sys.argv[1:]:
        s = summary(f)
        print(f"{f}: {s['n']} calls; shortlist words median {s['short'][0]}, 90th {s['short'][1]}"
              + (f"  FLAG: 90th percentile over {SHORTLIST_FLAG_90TH:,}" if s["flagged"] else "")
              + f"; instructions {s['instr'][0]}; input tokens median {s['tin'][0]}, 90th {s['tin'][1]};"
              f" cost median ${s['cost'][0]}, 90th ${s['cost'][1]}; model seconds median {s['secs'][0]}, 90th {s['secs'][1]}")
