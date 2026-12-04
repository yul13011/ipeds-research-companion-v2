"""Step 5: conversation-set scores by source, from the graders' scorecards (scripts/conversation_grade.py). Read-only.
The step 5 rows (st5_) are counted on their own."""
import csv
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import evaluation
from conversation_grade import OUT


def by_source(run):
    source = {r["conversation"]: ("step5" if r["conversation"].startswith("st5_") else r["source"]) for r in evaluation.rows()}
    out = defaultdict(lambda: [0, 0, {}])
    for r in csv.DictReader(open(OUT / f"scorecard_{run}.csv", encoding="utf-8")):
        o = out[source.get(r["conv"], "?")]
        o[0] += r["passed"] == "yes"
        o[1] += 1
        o[2][r["conv"]] = o[2].get(r["conv"], True) and r["passed"] == "yes"
    return {s: (v[0], v[1], sum(v[2].values()), len(v[2])) for s, v in out.items()}


if __name__ == "__main__":
    for run in sys.argv[1:]:
        print(run, "; ".join(f"{s} {a}/{b} ({c}/{d} whole)" for s, (a, b, c, d) in sorted(by_source(run).items())))
