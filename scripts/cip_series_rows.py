"""Change order (fields of study): add the approved four-digit CIP series to dictionary/category_codes.csv
(owner approval 2026-11-29). Run once; running again replaces the series rows it added.

    .venv\\Scripts\\python.exe scripts/cip_series_rows.py

From docs/reports/stage6/cip_series_draft.csv, with the owner's decisions:
- the 15 names cut off or differing only in punctuation in the CIP 2010 codebooks take the full CIP 2020 name, so
  those series keep one name across the change; the 20 real renames keep each era's own name;
- "biology" is a synonym of family 26, not of series 26.01;
- each series row is part of its table's series breakdown ("Degrees by series within a field", "Programs by series within a field"),
  whose total is the family named in `parent`; the degrees set holds award level and major at their defaults, like
  "Degrees by field of study";
- the family rows get `level` = family, the grand total (99) `level` = total; other rows leave both columns blank.
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODES = ROOT / "dictionary" / "category_codes.csv"
DRAFT = ROOT / "docs" / "reports" / "stage6" / "cip_series_draft.csv"
FULL_NAME = {"15.11", "16.15", "40.01", "45.05", "47.02", "47.03", "47.04", "47.06", "51.38",     # cut off at 80 characters
             "04.03", "14.10", "31.01", "31.03", "50.10", "52.19"}                                   # punctuation only
SETS = {"C_A": ("Degrees by series within a field", "AWLEVEL = 12; MAJORNUM = 1"), "CDEP": ("Programs by series within a field", "")}


def main():
    with open(CODES, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        header, rows = list(reader.fieldnames), list(reader)
    for extra in ("level", "parent"):
        if extra not in header:
            header.append(extra)
    rows = [r for r in rows if not (r["column"] == "CIPCODE" and (r.get("level") or "") == "series")]
    for r in rows:
        r.setdefault("level", ""), r.setdefault("parent", "")
        if r["column"] == "CIPCODE" and r["table"] in SETS:
            r["level"] = "total" if r["code"] == "99" else "family"
            if r["code"] == "26":
                r["synonyms"] = "biology"
    draft = list(csv.DictReader(open(DRAFT, encoding="utf-8")))
    latest = {}                                          # the CIP 2020 name of each series (C_A, latest years)
    for d in draft:
        if d["table"] == "C_A" and d["years"] in ("", "2020-2024"):
            latest[d["code"]] = d["label"]
    series = []
    for d in draft:
        d = dict(d)
        if d["code"] in FULL_NAME:
            d["label"] = latest[d["code"]]
        if d["code"] == "26.01":
            d["synonyms"] = ""
        name, fixed = SETS[d["table"]]
        d.update(breakdown_set=name, set_total="parent", set_fixed=fixed)
        last = series[-1] if series else None             # one row where only the cut-off name had split it
        if last and (last["table"], last["code"], last["label"], last["sum_of"]) == (d["table"], d["code"], d["label"], d["sum_of"]):
            a, b = (last["years"] or "2015-2024").split("-")[0], (d["years"] or "2015-2024").split("-")[-1]
            last["years"] = "" if (a, b) == ("2015", "2024") else f"{a}-{b}"
            continue
        series.append(d)
    at = max(i for i, r in enumerate(rows) if r["table"] == "CDEP" and r["column"] == "CIPCODE") + 1
    rows = rows[:at] + [{k: s.get(k, "") for k in header} for s in series] + rows[at:]
    with open(CODES, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header, lineterminator="\r\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(series)} series rows added ({sum(s['table'] == 'C_A' for s in series)} C_A, "
          f"{sum(s['table'] == 'CDEP' for s in series)} CDEP); {len(rows)} rows in category_codes.csv")


if __name__ == "__main__":
    main()
