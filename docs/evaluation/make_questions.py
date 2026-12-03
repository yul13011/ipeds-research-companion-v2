"""docs/evaluation/questions.csv: every question the runs use, in run order, with its expectation and latest result.

    .venv\\Scripts\\python.exe docs/evaluation/make_questions.py          # refresh the result columns from the scorecards
    .venv\\Scripts\\python.exe docs/evaluation/make_questions.py --rebuild-from-old-files   # the one-time build (below)

By default it only refreshes last_run, last_result, status, is_correct, question_type and failure_reason from the latest
scorecards (scripts/evaluation.py, refresh; the graders call the same step after every grading run). The rebuild
recreates the file from the old files and would lose later edits (the approved manual rows, the m03 expectation), so
it is kept only as the record of where each row came from.

Read from the files it replaces, which stay until the check in docs/reports/EVALUATION_CONSOLIDATION.md passed:
docs/test_questions.csv, docs/stage4/expectations.csv, docs/owner_questions.csv, page/explore.json (the examples not
asked elsewhere), docs/stage5d/badly_written.csv, docs/conversations/conversation_set.csv, and version 1's
evaluations/eval_set.py (copied here, so evaluation no longer reads version 1's folder). Latest results come from
docs/reports/stage4/scorecard_haiku_reading.csv and docs/reports/conversations/scorecard_haiku.csv. The "new" rows
are the manual-testing questions (docs/reports/stage6/manual_testing_notes.md), with drafted expectations.
After the switch, questions.csv is edited directly; this script is kept as the record of where each row came from.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "evaluation" / "questions.csv"
COLS = ["id", "source", "conversation", "turn", "question", "repeat", "held_out", "status", "last_run", "last_result",
        "category", "stage", "item", "kind", "expect", "measures", "schools", "groups", "operation", "schools_shown",
        "years_shown", "years", "must_show", "must_not", "figures", "note", "v1_expect"]
STAGE4_RUN, CONV_RUN = "haiku_reading", "haiku"


def read(path):
    return list(csv.DictReader(open(ROOT / path, encoding="utf-8")))


def norm(question):                                     # as stage4_run.norm
    return question.replace("’", "'").replace("–", "-").replace("—", "-").strip().lower()


# The manual-testing questions not yet in any set (owner list, 2026-12-01), expectations drafted from the notes.
NEW = [
 ("m01_womens_colleges", 1, "What is Mount Holyoke College's admissions rate, and how does it compare to other women's colleges?", "answer or ask",
  "DRVADM.DVADM01|rate:Admission rate", "166939", "", "Mount Holyoke College", "",
  "Issue 1: answers both parts, or gives Mount Holyoke's rate and asks which schools count as women's colleges (IPEDS has no flag; a reviewed "
  "list is planned for step 5); the comparison is never dropped silently"),
 ("m01_womens_colleges", 2, "Compare to other women's colleges", "ask or decline", "", "166939", "", "", "",
  "Issue 1: an offer close to the intent, in this order: name the schools; a related group IPEDS has; only then the national figure"),
 ("m01_womens_colleges", 3, "Yes", "answer", "", "166939", "", "", "no options open",
  "Issue 1: 'yes' carries out the offer made in turn 2"),
 ("m02_econ_phd", 1, "econ phd enrollment over the years", "decline or ask", "", "", "", "45.06|Economics", "Bureau of Economic Analysis",
  "Issue 2: says IPEDS has no enrollment by major for economics and offers research doctorates awarded in economics (CIP 45.06, award "
  "level 17) each year, as a runnable offer; no word-match 'closest matches' list"),
 ("m03_endowment", 1, "what is the average endowement of private non profits?", "answer", "", "", "Private not-for-profit", "average|mean", "",
  "Issue 4: the average endowment per private nonprofit school, stating how many schools and whether it is the mean or the median "
  "(owner convention pending); never a total"),
 ("m03_endowment", 2, "is this the average or total", "answer", "", "", "Private not-for-profit", "schools", "",
  "Issue 4: answers about the previous answer: 'That is the average (or total) across N private nonprofit schools'; not a definition"),
 ("m03_endowment", 3, "did you limit to private non profits?", "answer", "", "", "Private not-for-profit", "private", "",
  "Issue 4: 'Yes: N private nonprofit institutions, fiscal year 20XX'; not a definition of 'private'"),
 ("m04_ct_campuses", 1, "which schools are community colleges in CT? list the names", "answer", "", "", "", "Connecticut State Community College", "",
  "Issue 5: lists Connecticut State Community College (IPEDS's name for CT State; the one public 2-year school in Connecticut now)"),
 ("m04_ct_campuses", 2, "how many campuses does it have?", "decline or answer", "", "", "", "campus", "",
  "Issue 5: IPEDS doesn't count campuses; CT State was formed in 2023 from 12 colleges IPEDS listed separately; offers to list them or "
  "show their figures before the merger; keeps the school from turn 1"),
 ("m05_sat", 1, "I have an SAT of 1450. Which schools can I get in", "decline or ask", "", "", "", "SAT", "",
  "Issue 6: IPEDS can't predict admission and reports SAT by section, not as a total; offers schools where the section scores fall in "
  "the middle 50%, or ACT composite ranges; may ask for the section scores; no word-match list"),
 ("m05_sat", 2, "which schools have a median SAT score above 1500", "decline", "", "", "", "section|Math", "",
  "Issue 6: explains IPEDS has no total SAT median (a sum of section medians is not the median of totals); offers median Math or "
  "Reading and Writing above a level, or ACT composite median"),
]


def rebuild_from_old_files():
    sys.path.insert(0, str(ROOT.parent / "agent-redesign" / "evaluations"))
    import eval_set                                     # read once, here; nothing else reads version 1's folder
    exp = {(r["source"], r["case"], r["turn"]): r for r in read("docs/stage4/expectations.csv")}
    score = {(r["source"], r["case"], r["turn"]): r for r in read(f"docs/reports/stage4/scorecard_{STAGE4_RUN}.csv")}
    conv_score = {(r["conv"], r["turn"]): r for r in read(f"docs/reports/conversations/scorecard_{CONV_RUN}.csv")}
    rows = []

    def stage4_row(source, case, turn, question, repeat="no", extra=None):
        e = exp.get((source, str(case), str(turn))) or {}
        s = score.get((source, str(case), str(turn)))
        if s is None:
            status, result = "tested, not scored", ""          # a repeated turn: run for context, not scored
        else:
            scored = s["category"] in ("scored", "trend", "badly written")
            status, result = ("tested" if scored else "tested, not scored"), s["score"]
        rows.append(dict(id=f"{source}:{case}:{turn}", source=source, conversation=str(case), turn=turn, question=question,
                         repeat=repeat, held_out="no", status=status, last_run=STAGE4_RUN if s else "", last_result=result,
                         category=e.get("category", ""), stage=e.get("stage", ""), expect=e.get("expect", ""),
                         measures=e.get("measures", ""), schools=e.get("schools", ""), groups=e.get("groups", ""),
                         note=e.get("note", ""), **(extra or {})))

    log = {}
    for r in read("docs/test_questions.csv"):
        log.setdefault(r["conversation"], []).append(r)
    for conv, turns in log.items():
        for r in sorted(turns, key=lambda r: int(r["turn"])):
            stage4_row("log", conv, int(r["turn"]), r["question"], r["repeat"])
            if all(t["repeat"] == "yes" for t in turns):
                rows[-1].update(status="not run (all repeats)", last_run="", last_result="")
    cases = eval_set.all_cases()
    for c in cases:
        for i, t in enumerate(c["turns"]):
            stage4_row("eval", c["id"], i + 1, t["q"], extra=dict(v1_expect=json.dumps(dict(t["expect"], category=c["category"],
                                                                                                family=c.get("family", "")))))
    owner = {}
    for r in read("docs/owner_questions.csv"):
        owner.setdefault(r["case"], []).append(r)
    for case, turns in owner.items():
        for r in sorted(turns, key=lambda r: int(r["turn"])):
            stage4_row("owner", case, int(r["turn"]), r["question"], extra=dict(item=r["item"]))
    asked = {norm(r["question"]) for r in rows}
    topics = json.loads((ROOT / "page" / "explore.json").read_text(encoding="utf-8"))["topics"]
    for e in (e for t in topics for e in t["examples"]):
        if norm(e["question"]) not in asked:
            stage4_row("explore", e["id"], 1, e["question"])
    bad = {}
    for r in read("docs/stage5d/badly_written.csv"):
        bad.setdefault(r["case"], []).append(r)
    for case, turns in bad.items():
        for r in sorted(turns, key=lambda r: int(r["turn"])):
            stage4_row("bad", case, int(r["turn"]), r["question"], extra=dict(kind=r["kind"]))
    for r in read("docs/conversations/conversation_set.csv"):
        s = conv_score.get((r["conv"], r["turn"]))
        rows.append(dict(id=f"conversation:{r['conv']}:{r['turn']}", source="conversation", conversation=r["conv"], turn=int(r["turn"]),
                         question=r["question"], repeat="no", held_out="yes" if r["split"] == "test" else "no", status="tested",
                         last_run=CONV_RUN, last_result=("pass" if s["passed"] == "yes" else "fail") if s else "",
                         **{k: r[k] for k in ("expect", "measures", "schools", "groups", "operation", "schools_shown", "years_shown",
                                              "years", "must_show", "must_not", "figures")}, note=r["review"]))
    for case, turn, q, expect, measures, schools, groups, show, never, note in NEW:
        rows.append(dict(id=f"manual:{case}:{turn}", source="manual", conversation=case, turn=turn, question=q, repeat="no", held_out="no",
                         status="new", expect=expect, measures=measures, schools=schools, groups=groups, must_show=show,
                         must_not=never, note=note))
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in COLS})
    from collections import Counter
    print(len(rows), "rows;", dict(Counter(r["source"] for r in rows)), dict(Counter(r["status"] for r in rows)))


def main():
    sys.path.insert(0, str(ROOT / "scripts"))
    import evaluation
    if "--rebuild-from-old-files" in sys.argv[1:]:
        rebuild_from_old_files()
        print("rebuilt from the old files: re-apply the owner's later edits (approved manual rows, m03) before using it")
    counts = evaluation.refresh()
    print("is_correct by source:", dict(sorted(counts.items())))


if __name__ == "__main__":
    main()
