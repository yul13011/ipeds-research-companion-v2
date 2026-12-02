"""The one evaluation file, docs/evaluation/questions.csv, read for the run scripts and graders (owner request 2026-12-01).

    question_set()   the question set's conversations, in run order: (source, case, [(turn, question, repeat)])
    expectations()   the question set's expectations, keyed (source, case, turn), with the columns the grader reads
    conversations()  the conversation set's rows, with the columns of the old conversation_set.csv, and the approved
                     manual-testing conversations (owner decision 2026-12-01: in the runs from step 3 on)

"new" rows (drafted, waiting for the owner's review) are left out of every run until their status changes.
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "docs" / "evaluation" / "questions.csv"
QUESTION_SET = ("log", "eval", "owner", "explore", "bad")   # the question set (stage4_run); "conversation" is its own run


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


def conversations():
    keep = ("question", "expect", "operation", "measures", "schools", "groups", "schools_shown", "years_shown", "years",
            "must_show", "must_not", "figures")
    return [dict(conv=r["conversation"], turn=r["turn"], split="test" if r["held_out"] == "yes" else "dev",
                 **{k: r[k] for k in keep}, review=r["note"])
            for r in rows() if r["source"] in ("conversation", "manual") and r["status"] != "new"]
