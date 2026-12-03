"""Step 5 diagnosis (B): how often the model used its own "search" reply in past runs, and how often what the search
added ended up in the request it answered with. Reads run logs only; no API call."""
import json
import sys
from pathlib import Path

RUNS = sys.argv[1:] or ["logs/stage4/haiku_reading", "logs/conversations/haiku_p4a", "logs/conversations/haiku_p4b",
                        "logs/conversations/haiku_new_p4a", "logs/conversations/haiku_new_p4b",
                        "logs/conversations/about_p4", "logs/stage4/haiku_bad_p4a", "logs/stage4/haiku_bad_p4b"]


def used(row):
    reqs = [row.get("request")] + [p.get("request") for p in row.get("parts") or []]
    out = set()
    for r in filter(None, reqs):
        out |= {m["id"] for m in r.get("measures") or []} | {c.get("measure") for c in r.get("conditions") or []}
    return out


total = dict(turns=0, searched=0, searches=0, useful=0, declined=0, nothing=0)
for run in RUNS:
    path = Path(run) / "questions.jsonl"
    if not path.exists():
        continue
    t = dict(turns=0, searched=0, searches=0, useful=0, declined=0, nothing=0)
    for line in path.open(encoding="utf-8"):
        row = json.loads(line)
        if row.get("model") is None:                 # buttons: no model call
            continue
        t["turns"] += 1
        s = row.get("searches") or []
        if not s:
            continue
        t["searched"] += 1
        t["searches"] += len(s)
        added = {m for x in s for m in (x.get("added") or {}).get("measures") or []}
        if added & used(row):
            t["useful"] += 1
        elif row.get("outcome") in ("decline", "not_found", "no_figure") or str(row.get("outcome", "")).startswith("decline"):
            t["declined"] += 1
        if not added:
            t["nothing"] += 1
    print(f"{run}: {t}")
    for k in total:
        total[k] += t[k]
print("ALL:", total)
