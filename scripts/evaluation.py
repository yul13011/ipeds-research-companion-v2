"""The one evaluation file, docs/evaluation/questions.csv, read for the run scripts and graders (owner request 2026-12-01).

    question_set()   the question set's conversations, in run order: (source, case, [(turn, question, repeat)])
    expectations()   the question set's expectations, keyed (source, case, turn), with the columns the grader reads
    conversations()  the conversation set's rows, with the columns of the old conversation_set.csv, and the approved
                     manual-testing conversations (owner decision 2026-12-01: in the runs from step 3 on), and the
                     finance and coverage questions once approved

"new" rows (drafted, waiting for the owner's review) are left out of every run until their status changes.
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "docs" / "evaluation" / "questions.csv"
QUESTION_SET = ("log", "eval", "owner", "explore", "bad")   # the question set (stage4_run); "conversation" is its own run
CONVERSATION_STYLE = ("conversation", "manual", "finance", "coverage", "about")   # run and graded with the conversation
                                                                                 # set ("about": change B's set, P4)


def rows():
    return list(csv.DictReader(open(FILE, encoding="utf-8")))


def question_set():
    by = {}
    for r in rows():
        if r["source"] in QUESTION_SET and r["status"] != "new":
            by.setdefault((r["source"], r["conversation"]), []).append((int(r["turn"]), r["question"], r["repeat"] == "yes"))
    for (source, case), turns in by.items():
        if all(rep for _, _, rep in turns):             # a conversation made only of repeated questions is skipped
            continue
        yield source, case, sorted(turns)


def expectations():
    keep = ("category", "expect", "measures", "schools", "groups", "stage", "note")
    return {(r["source"], r["conversation"], r["turn"]): dict(source=r["source"], case=r["conversation"], turn=r["turn"],
                                                              **{k: r[k] for k in keep})
            for r in rows() if r["source"] in QUESTION_SET and r["category"]}


def conversations(include_new=False):
    """The conversation-style rows; rows with status "new" only when asked (a run naming their source, and grading)."""
    keep = ("question", "expect", "operation", "measures", "schools", "groups", "schools_shown", "years_shown", "years",
            "must_show", "must_not", "figures")
    return [dict(conv=r["conversation"], turn=r["turn"], source=r["source"], split="test" if r["held_out"] == "yes" else "dev",
                 **{k: r[k] for k in keep}, review=r["note"])
            for r in rows() if r["source"] in CONVERSATION_STYLE and (include_new or r["status"] != "new")]


# ---- derived columns: is_correct, question_type, failure_reason (owner request 2026-12-01)
# Recomputed from the graders' scorecards after every grading run (stage4_grade.py, conversation_grade.py call refresh),
# and by docs/evaluation/make_questions.py. Never edited by hand.
SCORED = ("scored", "trend", "badly written")           # the question-set categories that count in a scorecard
DERIVED = ("is_correct", "question_type", "failure_reason")
OPERATIONS = ("schools", "rank", "list", "breakdown", "group", "split", "count_schools", "school_vs_group", "define", "data_exists")


def kind_style(expect):
    """The expected kinds in one style: "answer|clarify|decline" (alphabetical), "ask" written "clarify"."""
    parts = [k.strip() for k in expect.replace(" or ", "|").split("|") if k.strip()]
    return "|".join(sorted({"clarify" if k == "ask" else k for k in parts}))


def _scorecard(path):
    return list(csv.DictReader(open(path, encoding="utf-8"))) if path.exists() else []


def _operation_used(run, source, case, turn):
    """The operation of the request behind a turn in a question-set run (logs/stage4/<run>/turns.jsonl), or None."""
    import json
    path = ROOT / "logs" / "stage4" / run / "turns.jsonl"
    if not hasattr(_operation_used, "cache"):
        _operation_used.cache = {}
    if run not in _operation_used.cache:
        found = {}
        for line in (path.read_text(encoding="utf-8").splitlines() if path.exists() else []):
            t = json.loads(line)
            reqs = t.get("requests") or []
            found[(t["source"], str(t["case"]), str(t["turn"]))] = reqs[0].get("operation") if reqs else None
        _operation_used.cache[run] = found
    return _operation_used.cache[run].get((source, case, turn))


def _type(op, trend):
    if op and trend:
        return f"{op} + trend"
    return op or ("trend" if trend else "unclear")


def _stage4_derived(r, s, run):
    """is_correct, question_type, failure_reason for a question-set row from its scorecard row (stage4_grade.py)."""
    expect = set(s["expect"].split("|")) - {""}
    trend = r["category"] == "trend" or "trend" in expect
    ok, reason = "", ""
    if s["category"] in SCORED:
        score = s["score"]
        if score in ("correct answer", "correct decline"):
            ok = "1"
        elif score == "clarifying question":            # correct only where the expectation allowed one (owner rule)
            ok = "1" if "clarify" in expect else "0"
            if ok == "0":
                reason = f"asked a clarifying question; expected {s['expect'] or 'no kind recorded'}"
        elif score == "wrong reading":
            ok = "0"
            auto = []
            if s["got"] not in expect and not (s["got"] == "answer" and "trend" in expect):
                auto.append(f"got {s['got']}, expected {s['expect'] or 'no kind recorded'}")
            if s["measure_right"] == "False":
                auto.append("measure not the expected one")
            if s["schools_right"] == "False":
                auto.append("schools or group not the expected ones")
            reason = s["why"] or "; ".join(auto)
    op = _operation_used(run, r["source"], r["conversation"], r["turn"]) if ok == "1" and s["got"] == "answer" else None
    return ok, _type(op if op in OPERATIONS else None, trend), reason


def _conversation_type(r):
    ops = r["operation"]
    trend = r["years_shown"] in ("each", "sum", "average") and ".." in r["years"]
    return _type(ops if ops and all(o in OPERATIONS for o in ops.split("|")) else None, trend)


def refresh(stage4_run=None, conversation_run=None):
    """Bring last_run, last_result, status and the three derived columns up to date from the latest scorecards:
    docs/reports/stage4/scorecard_<stage4_run>.csv and docs/reports/conversations/scorecard_<conversation_run>.csv.
    A run left as None keeps the run already recorded on each row. Returns the counts of is_correct by source."""
    from collections import Counter
    table = rows()
    base = [c for c in table[0] if c not in DERIVED]
    at = base.index("last_result") + 1                  # the three derived columns right after last_result
    cols = base[:at] + list(DERIVED) + base[at:]
    recorded = Counter(r["last_run"] for r in table if r["source"] in QUESTION_SET and r["last_run"])
    s4 = stage4_run or (recorded.most_common(1)[0][0] if recorded else None)
    conv_rec = Counter(r["last_run"] for r in table if r["source"] in CONVERSATION_STYLE and r["last_run"])
    cv = conversation_run or (conv_rec.most_common(1)[0][0] if conv_rec else None)
    s4_rows = {(s["source"], s["case"], s["turn"]): s for s in _scorecard(ROOT / "docs" / "reports" / "stage4" / f"scorecard_{s4}.csv")} if s4 else {}
    cv_rows = {(s["conv"], s["turn"]): s for s in _scorecard(ROOT / "docs" / "reports" / "conversations" / f"scorecard_{cv}.csv")} if cv else {}
    for r in table:
        r["expect"] = kind_style(r["expect"]) if r["source"] in CONVERSATION_STYLE else r["expect"]
        if r["source"] in QUESTION_SET:
            s = s4_rows.get((r["source"], r["conversation"], r["turn"]))
            if s is None:                                # not in that run: its earlier result, if any, is kept
                if not r["is_correct"]:
                    r["question_type"] = _type(None, r["category"] == "trend" or "trend" in r["expect"])
                continue
            r["status"] = "tested" if s["category"] in SCORED else "tested, not scored"
            r["last_run"], r["last_result"] = s4, s["score"]
            r["is_correct"], r["question_type"], r["failure_reason"] = _stage4_derived(r, s, s4)
        elif r["source"] in CONVERSATION_STYLE:
            r["question_type"] = _conversation_type(r)
            s = cv_rows.get((r["conversation"], r["turn"]))
            if s is None or s.get("got") in (None, ""):  # not in that run (a run of some sources only): earlier result kept
                continue
            r["status"], r["last_run"] = "tested", cv
            r["last_result"] = "pass" if s["passed"] == "yes" else "fail"
            r["is_correct"] = "1" if s["passed"] == "yes" else "0"
            r["failure_reason"] = s["why"] if s["passed"] != "yes" else ""
    with open(FILE, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in table:
            w.writerow({k: r.get(k, "") for k in cols})
    return Counter((r["source"], r["is_correct"] or "blank") for r in table)
