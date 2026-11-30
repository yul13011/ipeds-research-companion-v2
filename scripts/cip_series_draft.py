"""Change order (fields of study): draft the four-digit CIP series as category_codes.csv rows, for owner review.
Nothing is loaded: the draft goes to docs/reports/stage6/cip_series_draft.csv.

    .venv\\Scripts\\python.exe scripts/cip_series_draft.py

- Names come from each release's codebook value set for CIPCODE (C<year>_A for degrees, C<year>DEP for programs),
  trimmed; consecutive releases with the same name share one row, with its `years`.
- C_A: the series is its own row in the data (direct rows). CDEP: the data has only two- and six-digit codes, so the
  series row is `sum_of` its six-digit programs in that release's value set; a change in that list starts a new row.
- `level` (series) and `parent` (the two-digit family) are new columns.
- Synonyms: a short hand-made list of obvious ones (SYNONYMS below), for review.
- Also writes docs/reports/stage6/cip_2010_2020_changes.csv: series whose code or name differs between the last CIP 2010
  release (2019-20) and the first CIP 2020 release (2020-21).
"""
import csv
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config

OUT = ROOT / "docs" / "reports" / "stage6"
SYNONYMS = {"45.06": "econ", "11.07": "computer science; CS", "26.01": "biology", "27.01": "math; maths",
            "40.08": "physics", "40.05": "chemistry; chem", "45.10": "political science; poli sci; government",
            "45.11": "sociology", "54.01": "history", "23.01": "English", "51.38": "nursing", "22.01": "law",
            "51.12": "medicine", "42.01": "psychology, general", "38.01": "philosophy", "45.02": "anthropology"}
COLUMNS = ["table", "column", "code", "label", "synonyms", "role", "default", "breakdown_set", "set_total", "set_fixed",
           "statement", "years", "same_as", "sum_of", "level", "parent"]


def span(years):
    return f"{years[0]}-{years[-1]}" if len(years) > 1 else str(years[0])


def value_sets(db, kind):
    """{year: {code: label}} for one table's CIPCODE value set (kind '_A' or 'DEP')."""
    out = {}
    for year, code, label in db.execute("SELECT year, Codevalue, valueLabel FROM VALUESETS WHERE varName = 'CIPCODE' "
                                        "AND TableName = 'C' || year || ?", (kind,)):
        out.setdefault(year, {})[code.strip()] = (label or "").strip()
    return out


def rows_for(table, sets, families):
    """One row per series and run of consecutive years with the same name (and, for CDEP, the same programs)."""
    years = sorted(sets)
    runs = {}
    for y in years:
        codes = sets[y]
        series = sorted(c for c in codes if len(c) == 5)
        if table == "CDEP":                           # CDEP has no series codes: they come from the six-digit programs
            series = sorted({c[:5] for c in codes if len(c) == 7})
        for s in series:
            if table == "CDEP":
                label = (value_sets.cache_a.get(y) or {}).get(s) or ""
                kids = ", ".join(sorted(c for c in codes if len(c) == 7 and c.startswith(s)))
            else:
                label, kids = codes[s], ""
            key = (s, label, kids)
            last = runs.get(s)
            if last and last[-1][0] == key and last[-1][1][-1] == years[years.index(y) - 1]:
                last[-1][1].append(y)
            else:
                runs.setdefault(s, []).append((key, [y]))
    out = []
    for s in sorted(runs):
        for (code, label, kids), ys in runs[s]:
            out.append(dict(table=table, column="CIPCODE", code=code, label=label, synonyms=SYNONYMS.get(code, ""),
                            role="part", default="", breakdown_set="", set_total="", set_fixed="", statement="",
                            years="" if len(ys) == len(years) else span(ys), same_as="", sum_of=kids, level="series",
                            parent=code[:2] if code[:2] in families else f"{code[:2]} (no family row)"))
    return out


def main():
    db = sqlite3.connect(f"file:{config.LOCAL_DB.as_posix()}?mode=ro", uri=True)
    families = {r["code"] for r in csv.DictReader(open(ROOT / "dictionary" / "category_codes.csv", encoding="utf-8"))
                if r["table"] == "C_A" and r["column"] == "CIPCODE"}
    a, dep = value_sets(db, "_A"), value_sets(db, "DEP")
    value_sets.cache_a = a
    rows = rows_for("C_A", a, families) + rows_for("CDEP", dep, families)
    with open(OUT / "cip_series_draft.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    before, after = {c: l for c, l in a[2019].items() if len(c) == 5}, {c: l for c, l in a[2020].items() if len(c) == 5}
    changes = [dict(code=c, cip2010_name=before.get(c, ""), cip2020_name=after.get(c, ""),
                    change="new in CIP 2020" if c not in before else "not in CIP 2020" if c not in after else "renamed")
               for c in sorted(set(before) | set(after)) if before.get(c) != after.get(c)]
    with open(OUT / "cip_2010_2020_changes.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["code", "cip2010_name", "cip2020_name", "change"])
        w.writeheader()
        w.writerows(changes)
    by = lambda t: [r for r in rows if r["table"] == t]
    print(f"C_A: {len(by('C_A'))} rows for {len({r['code'] for r in by('C_A')})} series; "
          f"CDEP: {len(by('CDEP'))} rows for {len({r['code'] for r in by('CDEP')})} series")
    print(f"series per release (C_A): " + ", ".join(f"{y}: {sum(len(c) == 5 for c in a[y])}" for y in sorted(a)))
    print(f"CIP 2010 to 2020: {sum(c['change'] == 'renamed' for c in changes)} renamed, "
          f"{sum(c['change'] == 'new in CIP 2020' for c in changes)} new, {sum(c['change'] == 'not in CIP 2020' for c in changes)} dropped")
    print("parents with no family row:", sorted({r['parent'] for r in rows if 'no family' in r['parent']}))


if __name__ == "__main__":
    main()
