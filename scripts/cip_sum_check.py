"""Change order (fields of study): does each four-digit CIP row in C_A equal the sum of its six-digit rows, and each
two-digit row the sum of its four-digit series, by school, award level and major, in every release? Every count column.
Also each grand total (99) against the sum of the two-digit families.

    .venv\\Scripts\\python.exe scripts/cip_sum_check.py [--out docs/reports/stage6/cip_sum_check.csv]

Prints one line per release and check: parent rows compared, rows that differ in any count column, child groups with
no parent row, and parent rows with no children. The differing rows go to the CSV. Missing values count as zero only
inside this comparison (a blank and a zero are reported alike); nothing here enters an answer.
"""
import argparse
import csv
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config

CHECKS = (("six-digit into four-digit", 7, 5), ("four-digit into two-digit", 5, 2), ("two-digit into grand total", 2, None))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs" / "reports" / "stage6" / "cip_sum_check.csv"))
    a = ap.parse_args()
    db = sqlite3.connect(f"file:{config.LOCAL_DB.as_posix()}?mode=ro", uri=True)
    counts = [r[1] for r in db.execute("PRAGMA table_info(C_A)") if r[1].startswith("C") and r[1] != "CIPCODE"]
    cols = ", ".join(f'"{c}"' for c in counts)
    bad_rows = []
    for (year,) in db.execute("SELECT DISTINCT year FROM C_A ORDER BY year").fetchall():
        rows = {}
        for u, m, aw, cip, *v in db.execute(f"SELECT UNITID, MAJORNUM, AWLEVEL, CIPCODE, {cols} FROM C_A WHERE year = ?", (year,)):
            rows[(u, m, aw, cip)] = [x or 0 for x in v]
        for label, child_len, parent_len in CHECKS:
            sums = defaultdict(lambda: [0] * len(counts))
            for (u, m, aw, cip), v in rows.items():
                if len(cip) == child_len and cip != "99":
                    parent = cip[:parent_len] if parent_len else "99"
                    s = sums[(u, m, aw, parent)]
                    for i, x in enumerate(v):
                        s[i] += x
            plen = parent_len or 2
            parents = {k: v for k, v in rows.items() if len(k[3]) == plen and (k[3] == "99") == (parent_len is None)}
            compared = differ = 0
            for k, v in parents.items():
                if k in sums:
                    compared += 1
                    if v != sums[k]:
                        differ += 1
                        cols_off = [c for c, x, y in zip(counts, v, sums[k]) if x != y]
                        bad_rows.append(dict(year=year, check=label, unitid=k[0], majornum=k[1], awlevel=k[2], cipcode=k[3],
                                             columns_that_differ="; ".join(cols_off), parent_ctotalt=v[0], children_ctotalt=sums[k][0]))
            orphans = sum(1 for k in sums if k not in parents)
            childless = sum(1 for k in parents if k not in sums)
            print(f"{year} {label}: {compared:,} parent rows compared, {differ:,} differ in any of {len(counts)} count columns; "
                  f"{orphans:,} child groups with no parent row; {childless:,} parent rows with no children", flush=True)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["year", "check", "unitid", "majornum", "awlevel", "cipcode", "columns_that_differ",
                                          "parent_ctotalt", "children_ctotalt"])
        w.writeheader()
        w.writerows(bad_rows)
    print(f"{len(bad_rows)} differing rows -> {a.out}")


if __name__ == "__main__":
    main()
