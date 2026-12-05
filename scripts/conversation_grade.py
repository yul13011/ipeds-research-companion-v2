"""Part A step 2: grade conversation-set runs (logs/conversations/<run>) against docs/evaluation/questions.csv (source "conversation").

    .venv\\Scripts\\python.exe scripts/conversation_grade.py haiku sonnet

Each turn is graded on four things, each only where the set fills in the column:
  kind      what came back: answer, clarify (a clarifying question or a school picker), decline; "a|b" accepts either
  request   the full request: operation, measures (with their row codes), schools (named and added), groups
  page      what the page shows: must_show and must_not phrases (any case), and every recorded figure in the table
  shape     schools_shown (each school, or one combined figure) and years_shown (one year, each year, or a sum or
            average shown as one figure), read from the table
A turn passes when every check that applies passes; a conversation passes when all its turns pass. Writes
docs/reports/conversations/scorecard_<run>.csv (one row per turn, each check and why it failed) and prints the scores
for the whole set, the dev part and the held-back test part.
"""
import csv
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config
from path.summary import years_spelled            # a year label is its two years, as in the app

sys.path.insert(0, str(ROOT / "scripts"))
import evaluation
OUT = ROOT / "docs" / "reports" / "conversations"
KINDS = {"answer": {"answer"}, "clarify": {"clarify", "picker"}, "decline": {"decline"}, "partial": {"answer", "decline"}}
KINDS["about"] = {"about"}                              # a reply about the last answer (change B, P4)
KINDS["ask"] = KINDS["clarify"]                         # the earlier spelling, still read
LABEL = re.compile(r"\b(\d{4})-(\d{2})\b")
SHOWN = {"each": {"each"}, "combined": {"total", "average"}}   # the set's schools_shown against the request's (P2,
                                                                # 2026-12-02): a request that says it is graded on it


def items(cell, sep=";"):
    return [x.strip() for x in (cell or "").split(sep) if x.strip()]


def parts(page):
    return page.get("pages") or [page]


def table_text(page):
    out = []
    for p in parts(page):
        t = p.get("table") or {}
        out += [str(c) for c in t.get("columns") or []] + [str(c) for r in t.get("rows") or [] for c in r]
    return "\n".join(out)


def page_text(page):
    out = [table_text(page)]
    for p in parts(page):
        for k in ("say", "message", "interpreted", "summary"):
            out.append(str(p.get(k) or ""))
        for k in ("options", "offers", "notes", "warnings", "candidates"):
            out += [json.dumps(x, default=str) if not isinstance(x, str) else x for x in p.get(k) or []]
    return "\n".join(out)


def has_figure(text, value):
    return re.search(r"(?<![\d.,])" + re.escape(value) + r"(?![\d,]|\.\d)", text) is not None


def check_kind(expect, page):
    want = set().union(*(KINDS[k.strip()] for k in expect.replace(" or ", "|").split("|")))   # "answer|clarify"
    got = {p.get("kind") for p in parts(page)} | {"about" for p in parts(page) if p.get("about")}   # a reply about the
                                                                    # last answer (change B) is shown as a decline
    return (bool(want & got), "" if want & got else f"got {'/'.join(sorted(map(str, got)))}")


def measure_matches(item, m, text=""):
    """One expected measure ("id" or "id[COL=code,...]", alternatives with |) against one request measure. An
    alternative written "id?phrase" counts only when the page names it with that phrase (owner decision 2026-12-01:
    the student count for a "degrees" question, only when the page says it used the student count)."""
    for alt in item.split("|"):
        alt, _, named = alt.partition("?")
        if named and named.lower() not in text.lower():
            continue
        mid, _, codes = alt.partition("[")
        if mid.strip() != m.get("id"):
            continue
        row = {str(r.get("column", "")).upper(): str(r.get("code")) for r in m.get("row") or []}
        want = dict(c.split("=") for c in items(codes.rstrip("]"), ","))
        if all(row.get(k.upper()) == v for k, v in want.items()):
            return True
    return False


def check_request(row, requests, text=""):
    if not row["operation"]:
        return None, ""
    if not requests:
        return False, "no request"
    best = None
    for req in requests:                                # a turn answered in parts passes if one part's request does
        why = []
        shown = SHOWN.get(row["schools_shown"], set())
        said = req.get("schools_shown")
        if said and shown and said not in shown:        # change A: the request says how schools are shown
            why.append(f"schools_shown {said}")
        by_shown = said in shown and req.get("operation") in ("group", "schools", "rank", "list")
        if req.get("operation") not in row["operation"].split("|") and not by_shown:
            why.append(f"operation {req.get('operation')}")
        got = (req.get("measures") or []) + [dict(id=c.get("measure"), row=[]) for c in req.get("conditions") or []
                                              if c.get("measure") not in {m.get("id") for m in req.get("measures") or []}]
        wants = [items(w) for w in row["measures"].split("||")]   # whole alternatives with || (step 5.3: one net price
        if wants[0] and not any(len(got) == len(want) and all(any(measure_matches(w, m, text) for m in got) for w in want)
                                for want in wants):              # total, or both kinds' totals together)
            why.append("measures " + ", ".join(str(m.get("id")) + "".join(f"[{r.get('column')}={r.get('code')}]" for r in m.get("row") or [])
                                              for m in got))
        ids = {s.get("id") if isinstance(s, dict) else s for s in (req.get("schools") or []) + (req.get("plus_schools") or [])}   # ids alone in older requests
        if row["operation"] and {int(x) for x in items(row["schools"])} != ids:
            why.append(f"schools {sorted(i for i in ids if i is not None)}")
        groups = set(req.get("groups") or []) - {"National universe"}
        want_g = items(row["groups"])
        if len(groups) != len(want_g) or not all(groups & set(g.split("|")) for g in want_g):
            why.append(f"groups {sorted(groups)}")
        if not why:
            return True, ""
        best = best or "; ".join(why)
    return False, best


def school_names(db, row):
    ids = [int(x) for x in items(row["schools"])]
    names = [n for (n,) in db.execute(f"SELECT INSTNM FROM directory WHERE year = (SELECT MAX(year) FROM directory) AND UNITID IN "
                                       f"({','.join('?' * len(ids))})", ids)] if ids else []
    for g in items(row["groups"]):
        names += [n for (n,) in db.execute("SELECT d.INSTNM FROM group_membership m JOIN directory d ON d.UNITID = m.unitid AND d.year = m.year "
                                            "WHERE m.group_name = ? AND m.year = (SELECT MAX(year) FROM directory)", (g.split("|")[0],))]
    return names


def labels_between(spec):
    first, _, last = spec.partition("..")
    a = int(first[:4])
    b = int((last or first)[:4])
    return [f"{y}-{(y + 1) % 100:02d}" for y in range(a, b + 1)]


def check_shape(row, page, names):
    why = []
    table = table_text(page)
    if row["schools_shown"]:
        shown = sum(1 for n in names if n in table)
        if row["schools_shown"] == "each" and len(names) > 1 and shown < 2:
            why.append(f"schools: {shown} named in the table, expected each school")
        if row["schools_shown"] == "combined" and shown:
            why.append(f"schools: {shown} shown separately, expected one combined figure")
    if row["years_shown"]:
        found = {f"{a}-{b}" for a, b in LABEL.findall(table)}
        if row["years_shown"] == "each" and row["years"]:
            missing = [y for y in labels_between(row["years"]) if y not in found]
            if missing:
                why.append(f"years: {len(missing)} of {len(labels_between(row['years']))} years missing ({missing[0]}...)")
        if row["years_shown"] in ("one", "sum", "average") and len(found) > 1:
            why.append(f"years: {len(found)} years in the table, expected {row['years_shown']}")
    if not (row["schools_shown"] or row["years_shown"]):
        return None, ""
    return not why, "; ".join(why)


NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
NEW_NUMBER = "{new number}"                             # must_not: the reply names a number the last answer did not show


def new_numbers(page, before):
    """Numbers in the reply (say and message) that are neither in the previous turn's page nor in this page's table."""
    said = " ".join(str(p.get("say") or "") + " " + str(p.get("message") or "" if p.get("about") else "")
                    for p in parts(page))                  # the model's reply only, not the dictionary's text
    have = {n.replace(",", "") for n in NUMBER.findall(years_spelled(page_text(before or {}) + " " + table_text(page)))}
    return [n for n in NUMBER.findall(years_spelled(said)) if n.replace(",", "") not in have]   # "2023-24": two years


def check_page(row, page, before=None):
    text, table, why = page_text(page).lower(), table_text(page), []
    why += [f"missing '{s}'" for s in items(row["must_show"]) if not any(x.lower() in text for x in s.split("|"))]
    why += [f"shows '{s}'" for s in items(row["must_not"]) if s != NEW_NUMBER and s.lower() in text]
    if NEW_NUMBER in items(row["must_not"]):
        why += [f"new number {n}" for n in new_numbers(page, before)]
    for f in items(row["figures"]):
        label, _, value = f.rpartition("=")
        if not any(has_figure(table, v) for v in value.split("|")):
            why.append(f"figure {label} {value} not in table")
    if not (row["must_show"] or row["must_not"] or row["figures"]):
        return None, ""
    return not why, "; ".join(why)


def grade_turn(row, rec, db, before=None):
    page = rec.get("page") or {}
    out = {}
    out["kind"] = check_kind(row["expect"], page)
    out["request"] = check_request(row, rec.get("requests") or [], page_text(page))
    out["page"] = check_page(row, page, (before or {}).get("page"))
    out["shape"] = check_shape(row, page, school_names(db, row))
    out["pass"] = all(v[0] is not False for v in out.values())
    return out


def grade(run, db, expected):
    recs = {(r["conv"], str(r["turn"])): r for r in map(json.loads, (config.LOG_DIR / "conversations" / run / "turns.jsonl")
                                                             .read_text(encoding="utf-8").splitlines())}
    rows, in_run = [], {c for c, _ in recs}
    for e in expected:
        if e["conv"] not in in_run:                     # a conversation this run didn't include (the manual rows before
            continue                                    # step 3, or a --split run): not graded, not counted
        rec = recs.get((e["conv"], e["turn"]))
        g = grade_turn(e, rec, db, recs.get((e["conv"], str(int(e["turn"]) - 1)))) if rec else {"pass": False, "kind": (False, "not run"), "request": (None, ""),
                                                "page": (None, ""), "shape": (None, "")}
        rows.append(dict(conv=e["conv"], turn=e["turn"], split=e["split"], question=e["question"], expect=e["expect"],
                         got=(rec or {}).get("page", {}).get("kind"), passed="yes" if g["pass"] else "no",
                         **{k: {True: "ok", False: "FAIL", None: ""}[g[k][0]] for k in ("kind", "request", "page", "shape")},
                         why="; ".join(f"{k}: {g[k][1]}" for k in ("kind", "request", "page", "shape") if g[k][0] is False),
                         seconds=(rec or {}).get("seconds"), cost_usd=(rec or {}).get("cost_usd"),
                         say="dropped" if (rec or {}).get("say_dropped") else "kept" if (rec or {}).get("say") else ""))
    return rows


def score(rows):
    convs = {}
    for r in rows:
        convs.setdefault(r["conv"], []).append(r["passed"] == "yes")
    return dict(turns=len(rows), turns_passed=sum(r["passed"] == "yes" for r in rows),
                conversations=len(convs), conversations_passed=sum(all(v) for v in convs.values()),
                failing=[c for c, v in convs.items() if not all(v)])


def main():
    runs = sys.argv[1:] or ["haiku", "sonnet"]
    expected = evaluation.conversations(include_new=True)   # rows not in a run are skipped
    db = sqlite3.connect(f"file:{config.LOCAL_DB.as_posix()}?mode=ro", uri=True)
    OUT.mkdir(parents=True, exist_ok=True)
    for run in runs:
        rows = grade(run, db, expected)
        with open(OUT / f"scorecard_{run}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        print(f"\n{run}")
        for part, sel in (("all", rows), ("dev", [r for r in rows if r["split"] == "dev"]), ("test", [r for r in rows if r["split"] == "test"])):
            s = score(sel)
            print(f"  {part:<4} turns {s['turns_passed']}/{s['turns']}   conversations {s['conversations_passed']}/{s['conversations']}")
        for k in ("kind", "request", "page", "shape"):
            n = [r[k] for r in rows if r[k]]
            print(f"  {k:<8} {n.count('ok')}/{len(n)} ok")
        said = [r["say"] for r in rows if r["say"]]
        print(f"  reply (say) {said.count('kept')} kept, {said.count('dropped')} dropped by the check")
        secs = sorted(r["seconds"] for r in rows if r["seconds"] is not None)
        cost = sum(r["cost_usd"] or 0 for r in rows)
        print(f"  median turn {secs[len(secs) // 2] if secs else '-'} s; cost ${cost:.2f}")
        print("  failing conversations: " + ", ".join(score(rows)["failing"]))
    counts = evaluation.refresh(conversation_run=runs[-1])       # questions.csv: last result and derived columns
    print(f"\nquestions.csv refreshed from {runs[-1]}: is_correct by source", dict(sorted(counts.items())))


if __name__ == "__main__":
    main()
