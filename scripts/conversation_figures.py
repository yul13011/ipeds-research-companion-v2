"""Records the expected figures of the conversation test set (docs/evaluation/questions.csv, `figures`),
each from its own SQL query on the local database, never from the app's code.

    .venv\\Scripts\\python.exe scripts/conversation_figures.py

A figure is written "label=value"; "a|b" means either form is accepted (an average shown rounded or with one decimal).
Years are release years: 2024 is the 2024-25 release (degrees awarded July 2023 to June 2024, fall 2024 enrollment).
"""
import csv
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config

SET = ROOT / "docs" / "evaluation" / "questions.csv"         # the conversation rows (owner request 2026-12-01)
IVY = "Ivy League"
YALE, HARVARD, PRINCETON, BROWN, MIT, STANFORD = 130794, 166027, 186131, 217156, 166683, 243744
THREE = (YALE, HARVARD, PRINCETON)


def one(db, sql, *args):
    return db.execute(sql, args).fetchone()[0]


def value(db, table, column, unitid, year, where=""):
    return one(db, f'SELECT "{column}" FROM "{table}" WHERE UNITID = ? AND year = ? {where}', unitid, year)


def members_sum(db, table, column, groups, years, where=""):
    """Sum of a column over the schools in every named group, each year's own members (the default membership)."""
    join = " ".join(f"JOIN group_membership g{i} ON g{i}.unitid = t.UNITID AND g{i}.year = t.year AND g{i}.group_name = ?"
                    for i in range(len(groups)))
    marks = ",".join("?" * len(years))
    return one(db, f'SELECT SUM(t."{column}") FROM "{table}" t {join} WHERE t.year IN ({marks}) {where}', *groups, *years)


def schools_sum(db, table, column, unitids, years, where=""):
    return one(db, f'SELECT SUM("{column}") FROM "{table}" WHERE UNITID IN ({",".join("?" * len(unitids))}) '
                   f'AND year IN ({",".join("?" * len(years))}) {where}', *unitids, *years)


def count(v):
    return f"{v:,.0f}"


def pct(v):
    return f"{v:.0f}%"


def dollars(v):
    return f"${v:,.0f}"


def mean(v):
    return f"{v:,.0f}|{v:,.1f}"


CS = "AND CIPCODE IN ('11.01', '11.07') AND AWLEVEL = 5 AND MAJORNUM = 1"   # the subject computer science (P4)
CS101 = "AND CIPCODE = '11.01' AND MAJORNUM = 1"
Y5 = (2020, 2021, 2022, 2023, 2024)
Y10 = tuple(range(2015, 2025))


def figures(db):
    v = lambda *a, **k: value(db, *a, **k)
    ivy_bach = lambda years: members_sum(db, "DRVC", "BASDEG", [IVY], years)
    nat_effy = members_sum(db, "EFFY_HS", "EFYTOTLT", ["National universe"], [2024])
    big = db.execute("SELECT COUNT(*), MAX(t.EFYTOTLT) FROM EFFY_HS t JOIN group_membership g ON g.unitid = t.UNITID AND g.year = t.year "
                     "AND g.group_name = 'National universe' WHERE t.year = 2024 AND t.EFYTOTLT > 10000").fetchone()
    big_ten_top = one(db, "SELECT MAX(t.ENRTOT) FROM DRVEF t JOIN group_membership g ON g.unitid = t.UNITID AND g.year = t.year "
                          "AND g.group_name = 'Big Ten Conference' WHERE t.year = 2024")
    out = {
        ("C01", 1): [("Yale 2015-16", count(v("DRVC", "BASDEG", YALE, 2015)))],
        ("C01", 2): [(f"{u} 2015-16", pct(v("DRVGR", "GBA6RTT", u, 2015))) for u in (YALE, BROWN, HARVARD)],
        ("C01", 3): [("Yale 2015-16", pct(v("DRVGR", "GBA6RTT", YALE, 2015))), ("Yale 2024-25", pct(v("DRVGR", "GBA6RTT", YALE, 2024)))],
        ("C02", 1): [("Brown 2015-16", pct(v("DRVGR", "GBA6RTT", BROWN, 2015))), ("Brown 2024-25", pct(v("DRVGR", "GBA6RTT", BROWN, 2024)))],
        ("C03", 1): [("Public 2-year NY", count(members_sum(db, "EFFY_HS", "EFYTOTLT", ["Public, 2-year", "State: New York"], [2024])))],
        ("C04", 1): [("UChicago 2024-25", dollars(v("DRVCOST", "CINSON", 144050, 2024))), ("Stanford 2024-25", dollars(v("DRVCOST", "CINSON", STANFORD, 2024)))],
        ("C04", 2): [("Yale fall 2024", pct(v("DRVADM", "DVADM01", YALE, 2024))), ("Brown fall 2024", pct(v("DRVADM", "DVADM01", BROWN, 2024)))],
        ("C04", 3): [("Yale fall 2015", pct(v("DRVADM", "DVADM01", YALE, 2015)))],
        ("C05", 1): [("RIT 2015-16", pct(v("DRVGR", "GBA6RTT", 195003, 2015))), ("RIT 2024-25", pct(v("DRVGR", "GBA6RTT", 195003, 2024)))],
        ("C05", 4): [("Drexel 2024-25", pct(v("DRVGR", "GBA6RTT", 212054, 2024)))],
        ("C06", 1): [("national 2024-25", count(nat_effy))],
        ("C06", 5): [("schools over 10,000", count(big[0]))],
        ("C06", 6): [("largest", count(big[1]))],
        ("C07", 2): [("FRCC enrollment fall 2024", count(v("DRVEF", "ENRTOT", 127200, 2024)))],
        ("C11", 1): [("WSU Tech fall 2024", count(v("DRVEF", "ENRTOT", 156107, 2024)))],
        ("C17", 2): [("Yale 2024-25", pct(v("SFA", "UAGRNTP", YALE, 2024)))],
        ("C19", 1): [("Yale fall 2024", count(v("DRVEF", "EFGRAD", YALE, 2024)))],
        ("C23", 1): [("Yale fall 2015", pct(v("DRVADM", "DVADM01", YALE, 2015))), ("Harvard fall 2024", pct(v("DRVADM", "DVADM01", HARVARD, 2024)))],
        ("C25", 1): [("Notre Dame fall 2024", count(v("DRVEF", "ENRTOT", 152080, 2024)))],
        ("C25", 2): [("Notre Dame fall 2024", count(v("DRVEF", "ENRTOT", 152080, 2024))), ("largest", count(big_ten_top))],
        ("C27", 1): [("Yale 11.01 all degrees 2024-25", count(schools_sum(db, "C_A", "CTOTALT", [YALE], [2024], CS101 + " AND AWLEVEL = 12")))],
        ("C27", 2): [("Yale 11.01 bachelor's 2024-25", count(schools_sum(db, "C_A", "CTOTALT", [YALE], [2024], CS101 + " AND AWLEVEL = 5")))],
        ("C27", 3): [("Yale 11.01 all degrees 2015-16", count(schools_sum(db, "C_A", "CTOTALT", [YALE], [2015], CS101 + " AND AWLEVEL = 12")))],
        ("C28", 1): [("Ivy 2024-25", count(ivy_bach([2024])))],
        ("C28", 2): [("Brown 2024-25", count(v("DRVC", "BASDEG", BROWN, 2024))), ("Yale 2024-25", count(v("DRVC", "BASDEG", YALE, 2024)))],
        ("C28", 3): [("Ivy 2024-25", count(ivy_bach([2024])))],
        ("C29", 1): [("Ivy 2020-21", count(ivy_bach([2020]))), ("Ivy 2024-25", count(ivy_bach([2024])))],
        ("C29", 2): [("Ivy 2020-21 to 2024-25 summed", count(ivy_bach(Y5)))],
        ("C29", 3): [("Ivy yearly mean 2020-21 to 2024-25", mean(ivy_bach(Y5) / 5))],
        ("C29", 4): [("Ivy 2020-21", count(ivy_bach([2020]))), ("Ivy 2024-25", count(ivy_bach([2024])))],
        ("C30", 1): [("Yale 2024-25", count(v("DRVC", "BASDEG", YALE, 2024))), ("Princeton 2024-25", count(v("DRVC", "BASDEG", PRINCETON, 2024)))],
        ("C30", 2): [("Yale 2020-21", count(v("DRVC", "BASDEG", YALE, 2020))), ("Princeton 2024-25", count(v("DRVC", "BASDEG", PRINCETON, 2024)))],
        ("C30", 3): [("three 2020-21", count(schools_sum(db, "DRVC", "BASDEG", THREE, [2020]))),
                     ("three 2024-25", count(schools_sum(db, "DRVC", "BASDEG", THREE, [2024])))],
        ("C30", 4): [("three, five years summed", count(schools_sum(db, "DRVC", "BASDEG", THREE, Y5)))],
        ("C30", 5): [(f"{u} five years summed", count(schools_sum(db, "DRVC", "BASDEG", [u], Y5))) for u in THREE],
        ("C31", 1): [("national 2024-25", count(members_sum(db, "C_A", "CTOTALT", ["National universe"], [2024], CS)))],
        ("C31", 2): [("national 2015-16", count(members_sum(db, "C_A", "CTOTALT", ["National universe"], [2015], CS))),
                     ("national 2024-25", count(members_sum(db, "C_A", "CTOTALT", ["National universe"], [2024], CS)))],
        ("C31", 3): [("national ten years summed", count(members_sum(db, "C_A", "CTOTALT", ["National universe"], Y10, CS)))],
    }
    for key in (("C01", 6), ("C01", 7)):
        out[key] = [("MIT 2024-25", pct(v("DRVGR", "GBA6RTT", MIT, 2024))), ("Stanford 2024-25", pct(v("DRVGR", "GBA6RTT", STANFORD, 2024)))]
    for key in (("C02", 2), ("C02", 3)):
        out[key] = out[("C02", 1)]
    for key in (("C06", 2), ("C06", 4)):
        out[key] = out[("C06", 1)]
    out[("C05", 5)] = out[("C05", 4)]
    out[("C11", 2)] = out[("C11", 1)]
    return out


def main():
    db = sqlite3.connect(f"file:{config.LOCAL_DB.as_posix()}?mode=ro", uri=True)
    found = figures(db)
    rows = list(csv.DictReader(open(SET, encoding="utf-8")))
    for r in rows:
        if r["source"] == "conversation":
            r["figures"] = "; ".join(f"{label}={val}" for label, val in found.get((r["conversation"], int(r["turn"])), []))
    with open(SET, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"figures recorded for {sum(1 for r in rows if r['figures'])} of {sum(r['source'] == 'conversation' for r in rows)} turns")


if __name__ == "__main__":
    main()
