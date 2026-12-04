"""Step 5.2: what showing the codes adds to each question's shortlist, over the questions of the given runs (no model
call). Prints the shortlist words without and with codes: median, 90th percentile, max; and the reference questions."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config
from path import interpret, shortlist

SHORT = ("measures", "terms", "schools", "groups", "rows", "sets", "outside", "explain")
REFERENCE = ["What was Yale's admission rate?", "Is Yale test optional?", "How many schools are test optional?",
             "Which Ivies are test optional?", "Which schools consider legacy?", "Net price by family income at Harvard"]


def words_of(short, q):
    _, parts = interpret.render(short, q)
    return sum(parts[k] for k in SHORT)


def both(q, db):
    short = shortlist.shortlist(q, db)
    bare = dict(short, measures=[{k: v for k, v in m.items() if k not in ("codes", "more_codes")} for m in short["measures"]])
    return words_of(bare, q), words_of(short, q)


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * len(xs)))]


if __name__ == "__main__":
    db = config.LOCAL_DB.as_posix()
    qs = []
    for f in sys.argv[1:]:
        qs += [json.loads(l)["question"] for l in (Path(f) / "questions.jsonl").read_text(encoding="utf-8").splitlines()]
    qs = list(dict.fromkeys(q for q in qs if q))
    pairs = [both(q, db) for q in qs]
    for name, i in (("without codes", 0), ("with codes", 1)):
        xs = [p[i] for p in pairs]
        print(f"{name:<14} median {pct(xs, .5)}  90th {pct(xs, .9)}  max {max(xs)}  mean {sum(xs) / len(xs):.0f}  ({len(xs)} questions)")
    added = [b - a for a, b in pairs]
    print(f"added          median {pct(added, .5)}  90th {pct(added, .9)}  max {max(added)}  mean {sum(added) / len(added):.0f}")
    for q in REFERENCE:
        print("  ", q, both(q, db))
