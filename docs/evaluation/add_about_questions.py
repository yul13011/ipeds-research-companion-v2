"""Part A, P4 (owner request 2026-12-02): the change B test set, docs/evaluation/about_questions_draft.csv (18
conversations, 40 turns), added to questions.csv as source "about", status "new". Each row was checked against the
data and the dictionary (corrections in docs/reports/PART_A_P4.md); the checks below are the grader's columns.
`{new number}` in must_not: the reply names a number that is not in the previous answer (scripts/conversation_grade.py).
Expect "about": the app's reply about the last answer (change B), shown as a decline marked `about`; "about|answer"
where running a request that shows what was asked is as good.
Run once: .venv\\Scripts\\python.exe docs/evaluation/add_about_questions.py"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import evaluation

NEW = "{new number}"
# id: (expect, measures, schools, groups, operation, schools_shown, years_shown, must_show, must_not)
CHECKS = {
    "b01:1": ("answer", "F_F1A.F1H02; F_F2.F2H02", "", "Private not-for-profit, 4-year or above", "group", "combined", "", "schools", ""),
    "b01:2": ("about|answer", "", "", "", "", "", "", "mean|average", f"{NEW}; median is the"),
    "b02:1": ("answer", "DRVEF.ENRTOT", "", "Ivy League", "group", "", "", "", ""),
    "b02:2": ("about|answer", "", "", "", "", "", "", "8|eight", NEW),
    "b03:1": ("answer", "COST2_NETPRICE.NPIST2; COST2_NETPRICE.NPGRN2", "", "Big Ten Conference; Public, 4-year or above", "group", "combined", "", "", ""),
    "b03:2": ("about|answer", "", "", "", "", "", "", "schools", NEW),
    "b03:3": ("about|answer", "", "", "", "", "", "", "University of Michigan|Ohio State", ""),
    "b04:1": ("answer", "DRVEF.ENRTOT", "204796", "", "schools", "", "", "Main Campus", ""),
    "b04:2": ("about|answer", "", "", "", "", "", "", "2024|fall", NEW),
    "b04:3": ("about|answer", "", "", "", "", "", "", "part-time|part time", NEW),
    "b05:1": ("answer", "DRVGR.GBA6RTT|DRVGR.GRRTTOT", "130794", "", "schools", "", "", "", ""),
    "b05:2": ("about|answer", "", "", "", "", "", "", "6|six|150", NEW),
    "b05:3": ("about|answer", "", "", "", "", "", "", "first-time|first time", NEW),
    "b06:1": ("answer|clarify", "", "147767", "", "", "", "", "Northwestern", ""),
    "b06:2": ("about|answer", "", "", "", "", "", "", "before|published", NEW),
    "b07:1": ("answer", "DRVGR.GBA6RTT|DRVGR.GRRTTOT", "166683; 243744; 110404", "Ivy League", "group|schools|rank", "each", "", "", ""),
    "b07:2": ("about|answer|decline", "", "", "", "", "", "", "", NEW),
    "b08:1": ("answer", "DRVC.BASDEG|DRVC.SBASDEG", "141060", "", "schools", "", "", "Spelman", ""),
    "b08:2": ("about|answer", "", "", "", "", "", "", "Completions|IPEDS", NEW),
    "b09:1": ("answer", "DRVADM.DVADM01", "161004", "", "schools", "", "", "Bowdoin", ""),
    "b09:2": ("about|answer", "", "", "", "", "", "", "admitted|applicants|applied", NEW),
    "b10:1": ("decline", "", "", "", "", "", "", "College Scorecard", ""),
    "b10:2": ("about|answer|decline", "", "", "", "", "", "", "earnings", NEW),
    "b10:3": ("answer|clarify|decline", "", "", "", "", "", "", "net price|graduation|cost", ""),
    "b11:1": ("decline|answer", "", "217156", "", "", "", "", "history", ""),
    "b11:2": ("answer", "", "217156", "", "", "", "", "History", ""),
    "b12:1": ("answer|clarify", "", "170976", "", "", "", "", "", ""),
    "b12:2": ("about|answer", "", "", "", "", "", "", "Ann Arbor|Madison|main campus", NEW),
    "b13:1": ("answer", "DRVF.F1TUFEPC", "", "Flagship universities", "group", "", "", "unweighted", ""),
    "b13:2": ("about|answer", "", "", "", "", "", "", "unweighted|equally|simple average|mean of the schools' percentages", NEW),
    "b14:1": ("answer", "C_A.CTOTALT[CIPCODE=S:Computer science]", "130794", "", "schools", "", "", "11.01", ""),
    "b14:2": ("about|answer", "", "", "", "", "", "", "11.01|first major|first majors", NEW),
    "b15:1": ("answer", "DRVF.F1ENDMFT; DRVF.F2ENDMFT", "", "Baccalaureate Colleges: Arts & Sciences Focus; New England", "rank|group", "", "", "", ""),
    "b15:2": ("about|answer|decline", "", "", "", "", "", "", "", f"{NEW}; donor; history of"),
    "b16:1": ("about|clarify|decline", "", "", "", "", "", "", "", "median is the"),
    "b17:1": ("answer", "COST2_NETPRICE.NPIST2; COST2_NETPRICE.NPGRN2", "139755", "", "schools", "", "", "", ""),
    "b17:2": ("about|answer", "", "", "", "", "", "", "net price", NEW),
    "b18:1": ("answer", "F_F1A.F1H02; F_F2.F2H02", "166027", "", "schools", "", "each", "", ""),
    "b18:2": ("about|answer", "", "", "", "", "", "", "nominal|not adjusted|as reported", NEW),
    "b18:3": ("answer", "F_F1A.F1H02; F_F2.F2H02", "166027; 130794; 186131", "", "schools", "each", "each", "", ""),
}


def main():
    draft = list(csv.DictReader(open(ROOT / "docs/evaluation/about_questions_draft.csv", encoding="utf-8")))
    assert len(draft) == 40 and set(f"{d['conversation']}:{d['turn']}" for d in draft) == set(CHECKS)
    path = ROOT / "docs/evaluation/questions.csv"
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fields, rows = reader.fieldnames, list(reader)
    rows = [r for r in rows if r["source"] != "about"]           # rerunnable
    for d in draft:
        key = f"{d['conversation']}:{d['turn']}"
        expect, measures, schools, groups, op, shown, years_shown, show, must_not = CHECKS[key]
        r = dict.fromkeys(fields, "")
        r.update(id=d["id"], source="about", conversation=d["conversation"], turn=d["turn"], question=d["question"],
                 repeat="no", held_out="no", status="new", question_type=d["domain"], expect=expect, measures=measures,
                 schools=schools, groups=groups, operation=op, schools_shown=shown, years_shown=years_shown,
                 must_show=show, must_not=must_not, note=d["expectation_note"])
        rows.append(r)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "rows;", sum(r["source"] == "about" for r in rows), "about")


if __name__ == "__main__":
    main()
