"""Step 5, Fetch: one query routine per operation, built by code from the resolved plan.

Every figure comes from here. Missing values stay missing: they are never counted as zero, and
each table says how many schools had no value. Group rates and averages add up the counts
across schools first and divide once (rates.csv), never averaging school figures.
"""
import copy
import sys
from collections import defaultdict


class Data:
    def __init__(self, db, year=None):                 # the latest year, unless a trend asks for another
        self.db = db
        self.year = year or db.execute("SELECT MAX(year) FROM directory").fetchone()[0]

    def q(self, sql, *args):
        return self.db.execute(sql, args).fetchall()

    def column(self, table, column, rows=None, extra=None, units=None):
        """{UNITID: value} for one column, on the row the plan names. `units` limits it to a few schools. A row that
        IPEDS reports only through its parts (a CIP series in programs offered, category_codes.csv `sum_of`) is the
        sum of those parts at each school; a school with none of them has no value, not zero."""
        where, args, summed = ["year = ?"], [self.year], False
        for c, code in {**(rows or {}), **(extra or {})}.items():
            parts = self.parts_of(table, c, code)
            if parts:
                where.append(f'CAST("{c}" AS TEXT) IN ({",".join("?" * len(parts))})')
                args += parts
                summed = True
            else:
                where.append(f'CAST("{c}" AS TEXT) = ?')
                args.append(code)
        if units:
            where.append(f"UNITID IN ({','.join('?' * len(units))})")
            args += list(units)
        if summed:
            return dict(self.q(f'SELECT UNITID, SUM("{column}") FROM "{table}" WHERE {" AND ".join(where)} GROUP BY UNITID', *args))
        return dict(self.q(f'SELECT UNITID, "{column}" FROM "{table}" WHERE {" AND ".join(where)}', *args))

    def parts_of(self, table, column, code):
        """The codes a series, subject or summed row (first and second majors) adds up in this year (category_codes.csv
        `sum_of`; subjects.csv), or None."""
        if not hasattr(self, "_parts"):
            self._parts = {}
            for t, c, k, summed, years in self.q('SELECT "table", "column", code, sum_of, years FROM dict_category_codes '
                                                 "WHERE level IN ('series', 'subject', 'sum') AND sum_of IS NOT NULL"):
                first, _, last = (years or "0-9999").partition("-")
                if int(first) <= self.year <= int(last or first):
                    self._parts[(t, c.upper(), str(k))] = [x.strip() for x in summed.split(",") if x.strip()]
        return self._parts.get((table, column.upper(), str(code)))

    def label(self, table, column, code):
        """A code's IPEDS label; where the codebook gives none, the code itself (and the answer says so)."""
        if isinstance(code, float) and code.is_integer():   # stored as 1.0, labelled as 1
            code = int(code)
        row = self.q('SELECT label FROM value_labels WHERE local_table=? AND "column"=? AND code=? ORDER BY year = ? DESC, year DESC',
                     table, column.upper(), str(code), self.year)
        if not row:
            self.unlabelled = True
        return row[0][0] if row else code

    def reason(self, table, column, unitid):
        row = self.q('SELECT reason FROM _missing_reasons WHERE local_table=? AND "column"=? AND unitid=? AND year=?',
                     table, column, unitid, self.year)
        return row[0][0] if row else "No value reported"

    def names(self, ids):
        return {u: (n, s) for u, n, s in self.q(f"SELECT UNITID, INSTNM, STABBR FROM directory WHERE year = ? AND "
                                                  f"UNITID IN ({','.join('?' * len(ids))})", self.year, *ids)} if ids else {}


class _Blank(dict):
    def __missing__(self, key):
        return ""


def say(db, key, **fields):
    """A message to the user, from the "message" rows of terms.csv."""
    row = db.execute("SELECT statement FROM dict_terms WHERE term = 'message' AND reading = ?", (key,)).fetchone()
    return ((row[0] if row else "") or "").format_map(_Blank(fields)).strip()


def cell(value, unit):
    """A figure with its unit, so show can format it. Missing stays None."""
    return None if value is None else (value, unit or "count")


def unit_of(m):
    """The unit a figure is shown in. A rate computed from counts takes the unit of its ready-made measure."""
    return {"computed from counts": "average", "dollars": "average"}.get(m["unit"], m["unit"])


def count_column(data, ref, category, code, units=None):
    """{UNITID: count}. A rates.csv count may add columns ("OM.OMENRYI + OM.OMENRAI"): a school missing any is missing."""
    got = [data.column(t, c, extra={category: code} if category else None, units=units)
           for t, _, c in (piece.strip().partition(".") for piece in ref.split("+"))]
    if len(got) == 1:
        return got[0]
    return {u: sum(x[u] for x in got) for u in got[0] if all(x.get(u) is not None for x in got)}


def school_values(m, data, units=None):
    """{UNITID: value} for a measure. A computed rate divides each school's own counts. A measure by kind of
    school takes, for each school, the part that applies to it."""
    if m.get("parts"):
        out = {}
        for p in m["parts"]:
            out.update({u: v for u, v in school_values(p, data, units).items() if u in p["members"]})
        return out
    if m["column"]:
        return data.column(m["table"], m["column"], m["rows"], units=units)
    out = {}
    for r in m["rates"]:
        num = count_column(data, r["numerator"], r["category"], r["numerator_code"], units)   # only the schools asked
        den = count_column(data, r["denominator"], r["category"], r["denominator_code"], units)  # for (Issue 9)
        for u in num.keys() & den.keys():
            if (r["members"] is None or u in r["members"]) and num[u] is not None and den[u]:
                out[u] = num[u] if r["method"] == "weighted average" else num[u] / den[u] * (100 if m["unit"] == "percent" else 1)
    return out


def school_counts(m, data):
    """{UNITID: (numerator, denominator, rate row)} for the counts behind a rate, one rate row per school."""
    out = {}
    for r in m["rates"]:
        num = count_column(data, r["numerator"], r["category"], r["numerator_code"])
        den = count_column(data, r["denominator"], r["category"], r["denominator_code"])
        for u in num.keys() | den.keys():
            if r["members"] is None or u in r["members"]:
                out.setdefault(u, (num.get(u), den.get(u), r))
    return out


def group_figure(m, members, data):
    """One figure for a set of schools. Returns a list of rows: label, value, reporting, missing, numerator, denominator."""
    if m.get("method") == "unweighted":                 # a ratio with no counts: the plain mean of school values
        values = data.column(m["table"], m["column"], m["rows"])
        got = [values[u] for u in members if values.get(u) is not None]
        what = "percentages" if unit_of(m) == "percent" else "values"
        return [dict(label=f"{m['name']} (unweighted average of {len(got)} schools' {what})", value=sum(got) / len(got) if got else None,
                     reporting=len(got), missing=len(members) - len(got), numerator=None, denominator=None, form=m["form"])]
    if m.get("method") in ("sum", "mean"):              # mean: the total divided by the schools reporting (Part A)
        values = data.column(m["table"], m["column"], m["rows"])
        got = [values[u] for u in members if values.get(u) is not None]
        mean = m["method"] == "mean"
        value = (sum(got) / len(got) if mean else sum(got)) if got else None
        return [dict(label=m["name"] + (" (mean per school)" if mean else ""), value=value, reporting=len(got),
                     missing=len(members) - len(got), numerator=None, denominator=None, form=m["form"])]
    out = []
    for r in m["rates"]:
        scope = members if r["members"] is None else members & r["members"]
        if not scope:
            continue
        num = count_column(data, r["numerator"], r["category"], r["numerator_code"])
        den = count_column(data, r["denominator"], r["category"], r["denominator_code"])
        both = [u for u in scope if num.get(u) is not None and den.get(u)]
        top = sum(num[u] * den[u] if r["method"] == "weighted average" else num[u] for u in both)
        bottom = sum(den[u] for u in both)
        scale = 100 if unit_of(m) == "percent" else 1    # school figures are stored as percents; counts give a share
        out.append(dict(label=m["name"] + (f" ({r['applies_to']})" if len(m["rates"]) > 1 and r["applies_to"] else ""),
                        value=scale * top / bottom if bottom else None, reporting=len(both), missing=len(scope) - len(both),
                        numerator=top, denominator=bottom, form=r["form"]))
    return out


def shown(m, value, data):
    """A value as the user sees it: a coded answer becomes its label."""
    if value is not None and m["unit"] == "coded":
        return data.label(m["table"], m["column"], value)
    return cell(value, unit_of(m))


def additive_total(measures, data):
    """If the measures are the parts of a set marked 'sum of parts', the name of that set."""
    if len(measures) < 2 or not all(m["column"] for m in measures):   # one measure is its own total
        return None
    tables = {m["table"] for m in measures}
    row = data.q("SELECT set_name FROM breakdown_sets WHERE status='additive' AND \"table\"=?", next(iter(tables)))
    if len(tables) == 1 and row:
        parts = {p for (p,) in data.q("SELECT part FROM breakdown_parts WHERE set_name=? AND \"table\"=?", row[0][0], next(iter(tables)))}
        if {m["column"] for m in measures} <= parts:
            return row[0][0]
    return None


def campus_notes(plan, data, result, shown):
    """For each school shown, the note that IPEDS reports its data together with a related campus, where it does."""
    templates = plan.get("campus_notes") or {}
    for flag_column, parent_column in {tuple(m["parent_child"]) for m in plan["measures"] if m.get("parent_child")}:
        for u in shown:
            row = data.q(f'SELECT "{flag_column}", "{parent_column}" FROM FLAGS WHERE UNITID=? AND year=?', u, data.year)
            if not row or row[0][0] not in (1, 2):
                continue
            flag, parent = row[0]
            if flag == 2:
                campuses = data.names([parent]).get(parent, (str(parent),))[0]
            else:
                children = [c for (c,) in data.q(f'SELECT UNITID FROM FLAGS WHERE "{parent_column}"=? AND "{flag_column}"=2 '
                                                 'AND year=?', u, data.year)]
                campuses = ", ".join(sorted(n for n, _ in data.names(children).values()))
            note = templates.get(str(flag), "").format(school=data.names([u]).get(u, (str(u),))[0], campuses=campuses)
            if note and note not in result["warnings"]:
                result["warnings"].append(note)


def shown_schools(plan, result):
    """The schools an answer names: the schools asked about, or the schools listed in its table."""
    if plan["operation"] in ("rank", "list"):
        return result.get("listed", [])
    return [s["id"] for s in plan["schools"]]


def fetch(plan, db):
    result = dict(columns=[], rows=[], counts_columns=[], counts=[], notes=[], missing=[], warnings=[])
    if plan.get("trend"):                               # chosen years, or one earlier year: path/trend.py
        from path import trend
        trend.answer(plan, db, result, sys.modules[__name__])
        second_majors(plan, db, result)
        return result
    data = Data(db)
    plan = with_conditions(plan, data, result)
    OPS[plan["operation"]](plan, data, result)
    look_around(plan, db, result)                       # change C: an empty field of study, its related rows
    second_majors(plan, db, result)
    campus_notes(plan, data, result, shown_schools(plan, result))
    if getattr(data, "unlabelled", False):              # a coded answer the codebook gives no label for
        result["notes"].append(say(db, "no label"))
    return result


def schools(plan, data, result):
    ids = [s["id"] for s in plan["schools"]]
    columns, merged = [], {}                            # measures with the same heading share one column
    heading = lambda m: m.get("shown_as") or m["name"]
    rows_by = defaultdict(list)                         # a measure asked for at several category rows keeps one column
    [rows_by[heading(m)].append(m["rows"]) for m in plan["measures"] if m["rows"] not in rows_by[heading(m)]]
    for m in plan["measures"]:                          # each, and every one of them names its row (owner decision 2026-11-26)
        key = heading(m)
        if len(rows_by[key]) > 1:
            key += "".join(f", {x}" for x in m.get("row_labels", []))
        if key not in merged:
            merged[key] = []
            columns.append(key)
        merged[key].append(m)
    total = additive_total(plan["measures"], data)
    result["columns"] = ["School"] + columns + (["Total"] if total else [])
    values = {id(m): school_values(m, data, ids) for m in plan["measures"]}
    counts = {id(m): school_counts(m, data) for m in plan["measures"] if m["rates"]}
    for s in plan["schools"]:
        row = [s["name"]]
        for key in columns:
            got = next((values[id(m)].get(s["id"]) for m in merged[key] if values[id(m)].get(s["id"]) is not None), None)
            row.append(shown(merged[key][0], got, data))
            if got is None:
                m = merged[key][0]
                result["missing"].append(f"{s['name']}, {key}: {data.reason(m['table'], m['column'], s['id']) if m['column'] else 'No value'}")
        if total:
            parts = [v[0] for v in row[1:] if v is not None]
            row.append(cell(sum(parts) if parts else None, "count"))
        result["rows"].append(row)
    result["counts_columns"] = ["School", "Measure", "Numerator", "Denominator", "How combined"]
    for m in plan["measures"]:
        for s in plan["schools"]:
            if id(m) in counts and s["id"] in counts[id(m)]:
                num, den, r = counts[id(m)][s["id"]]
                result["counts"].append([s["name"], m["name"], cell(num, "count"), cell(den, "count"),
                                         f"{r['numerator']} / {r['denominator']}"])


def rank(plan, data, result):
    m = plan["measures"][0]
    members = plan["members"]
    values = school_values(m, data)
    counts = school_counts(m, data) if m["rates"] else {}
    kept, no_value, small = [], 0, 0
    for u in members:
        v = values.get(u)
        if v is None or v <= 0:
            no_value += 1
            continue
        if plan["guard"] and (counts.get(u, (None, None))[1] or 0) < plan["guard"]:
            small += 1
            continue
        kept.append((v, u))
    kept.sort(key=lambda x: -x[0] if plan["sort"]["order"] == "highest" else x[0])
    top = kept[:plan["sort"]["limit"]]
    names = data.names([u for _, u in top])
    result["listed"] = [u for _, u in top]
    result["columns"] = ["Rank", "School", "State", m["name"]] + (["Denominator"] if plan["guard"] else [])
    for i, (v, u) in enumerate(top, 1):
        result["rows"].append([i, names[u][0], names[u][1], cell(v, unit_of(m))] + ([cell(counts[u][1], "count")] if plan["guard"] else []))
    if not kept and plan.get("empty_ranking"):
        result["notes"].append(plan["empty_ranking"].format(scope=plan["scope"], measure=m["name"]))
    result["notes"].append(f"{len(kept):,} of {len(members):,} schools ranked; {no_value:,} left out with no value or a value of "
                           "zero or below" + (f"; {small:,} left out with fewer than {plan['guard']} in the denominator" if plan["guard"] else "") + ".")


def passes(value, comparison, target):
    if value is None:
        return False
    try:
        value, target = float(value), float(target)
    except (TypeError, ValueError):
        value, target = str(value), str(target)
    return {">": value > target, ">=": value >= target, "<": value < target, "<=": value <= target,
            "=": value == target, "!=": value != target}[comparison]


def filtered(plan, data):
    members = set(plan["members"])
    for c in plan["conditions"]:
        values = school_values(c["measure"], data)
        members = {u for u in members if passes(values.get(u), c["comparison"], c["value"])}
    return members


def with_conditions(plan, data, result):
    """Conditions hold for every operation, not only list and count (step 5.3 round 3, owner order 2026-12-05: no part of
    a request is dropped without a word): the group's schools, or the schools named, narrowed to those that meet them."""
    if not plan["conditions"] or plan["operation"] in ("list", "count_schools"):
        return plan
    if plan["members"] is not None:
        members = filtered(plan, data)
        result["notes"].append(say(data.db, "conditions applied", met=f"{len(members):,}", schools=f"{len(plan['members']):,}"))
        return dict(plan, members=[u for u in plan["members"] if u in members])
    kept = filtered(dict(plan, members=[s["id"] for s in plan["schools"]]), data)
    left = [s["name"] for s in plan["schools"] if s["id"] not in kept]
    if left:
        result["notes"].append(say(data.db, "conditions left out schools", names="; ".join(left)))
    return dict(plan, schools=[s for s in plan["schools"] if s["id"] in kept])


def listing(plan, data, result):
    members = filtered(plan, data)
    shown_measures = list({m["id"]: m for m in [c["measure"] for c in plan["conditions"]] + plan["measures"]}.values())
    values = [school_values(m, data) for m in shown_measures]
    names = data.names(sorted(members))
    result["listed"] = sorted(members)
    by_kind = next((m for m in shown_measures if m.get("parts")), None)   # one measure per kind of school: group by it
    part_of = {}
    if by_kind:
        for i, p in enumerate(by_kind["parts"]):
            part_of.update({u: (i, p) for u in members if u in p["members"] and u not in part_of})
    result["columns"] = (["Kind of school", "Measure"] if by_kind else []) + ["School", "State"] + [m["name"] for m in shown_measures]
    order = lambda u: (part_of.get(u, (len(part_of) + 1, None))[0], names[u][0])
    for u in sorted(members, key=order):
        kind = [part_of[u][1]["applies_to"], part_of[u][1]["name"]] if u in part_of else ["", ""] if by_kind else []
        result["rows"].append(kind + [names[u][0], names[u][1]] + [shown(m, v.get(u), data) for m, v in zip(shown_measures, values)])
    result["notes"].append(f"{len(members):,} of {len(plan['members']):,} schools meet the conditions.")
    if by_kind:
        for i, p in enumerate(by_kind["parts"]):
            n = sum(1 for u in members if part_of.get(u, (None,))[0] == i)
            result["notes"].append(f"{p['applies_to']}: {n:,} ({p['name']}).")


def count_schools(plan, data, result):
    members = filtered(plan, data) if plan["conditions"] else plan["members"]
    result["columns"] = ["Group", "Schools"]
    result["rows"].append([plan["scope"], cell(len(members), "count")])
    if plan["conditions"]:                              # the share, over the schools that reported every variable the
        reported = set(plan["members"])                 # conditions read; a school with no value is not in the base,
        for c in plan["conditions"]:                    # never counted as "no" (owner order 2026-12-05)
            values = school_values(c["measure"], data)
            reported = {u for u in reported if values.get(u) is not None}
        if reported:
            result["columns"] += ["Schools that reported", "Share of those reporting"]
            result["rows"][-1] += [cell(len(reported), "count"), cell(100 * len(members) / len(reported), "percent")]
        names = "; ".join(dict.fromkeys(c["measure"]["name"] for c in plan["conditions"]))
        result["notes"].append(say(data.db, "share of reporting schools", met=f"{len(members):,}", base=f"{len(reported):,}",
                                   group=plan["scope"], what=names, unreported=f"{len(plan['members']) - len(reported):,}"))


def group_rows(plan, members, data, result, prefix=()):
    for m in plan["measures"]:
        for g in group_figure(m, members, data):
            result["rows"].append(list(prefix) + [g["label"], cell(g["value"], unit_of(m)), cell(g["reporting"], "count"),
                                                  cell(g["missing"], "count")])
            if g["numerator"] is not None:
                result["counts"].append(list(prefix) + [g["label"], cell(g["numerator"], "count"), cell(g["denominator"], "count")])
            if g["missing"]:
                result["missing"].append(f"{' '.join(map(str, prefix))} {g['label']}: {g['missing']:,} schools had no value and are "
                                         "left out (not counted as zero).".strip())


def group(plan, data, result):
    result["columns"] = ["Measure", "Value", "Schools reporting", "Schools with no value"]
    result["counts_columns"] = ["Measure", "Numerator (sum)", "Denominator (sum)"]
    group_rows(plan, plan["members"], data, result)


def split(plan, data, result):
    column = plan["split"]
    by = defaultdict(set)
    for u, code in data.q(f'SELECT UNITID, "{column}" FROM directory WHERE year=?', data.year):
        if u in plan["members"]:
            by[code].add(u)
    result["columns"] = [column.title(), "Measure", "Value", "Schools reporting", "Schools with no value"]
    result["counts_columns"] = [column.title(), "Measure", "Numerator (sum)", "Denominator (sum)"]
    for code in sorted(by, key=lambda c: (c is None, c)):
        group_rows(plan, by[code], data, result, prefix=(data.label("HD", column, code),))


def school_vs_group(plan, data, result):
    """Each school named, beside the group (the group figure leaves the named schools out)."""
    result["columns"] = ["", "Measure", "Value", "Schools reporting", "Schools with no value"]
    result["counts_columns"] = ["", "Measure", "Numerator (sum)", "Denominator (sum)"]
    for school in plan["schools"]:
        for m in plan["measures"]:
            v = school_values(m, data, [school["id"]]).get(school["id"])
            result["rows"].append([school["name"], m["name"], cell(v, unit_of(m)), cell(int(v is not None), "count"),
                                   cell(int(v is None), "count")])
            num, den, _ = school_counts(m, data).get(school["id"], (None, None, None)) if m["rates"] else (None, None, None)
            if num is not None or den is not None:
                result["counts"].append([school["name"], m["name"], cell(num, "count"), cell(den, "count")])
            small = plan.get("small_cohort")
            if small and den is not None and den < small["threshold"]:
                result["warnings"].append(small["text"].format(school=school["name"], count=f"{den:,}", threshold=small["threshold"]))
    compared = {s["id"] for s in plan["schools"]}
    counted = plan["members"] - compared
    if not plan["members"] & compared:
        group_rows(plan, counted, data, result, prefix=(plan["scope"],))
        return
    for m in plan["measures"]:                          # schools compared are in the group: both counts in the label
        reporting = sum(g["reporting"] for g in group_figure(m, counted, data))    # (owner decision 2026-11-25)
        label = say(data.db, "group compared", group=plan.get("scope_name") or plan["scope"], total=f"{len(plan['members']):,}",
                    reporting=f"{reporting:,}")
        group_rows(dict(plan, measures=[m]), counted, data, result, prefix=(label,))


def part_figures(m, ids, data, single):
    """[(kind suffix, value, students)] for one part of a side-by-side set: a school's own figure and its count, or
    a group's figure pooled across students (each school's figure weighted by its count, the rates row: owner
    decision 2026-12-04), once for each kind of school the group holds."""
    if single:
        u = next(iter(ids))
        got = school_counts(m, data).get(u)
        return [("", school_values(m, data, [u]).get(u), got[1] if got else None)]
    live = [r for r in m["rates"] if r["members"] is None or r["members"] & ids]
    rows = group_figure(dict(m, rates=live, method=None), ids, data)
    return [(f" ({r['applies_to']})" if len(live) > 1 and r["applies_to"] else "", g["value"], g["denominator"] or None)
            for r, g in zip(live, rows)]


def side_by_side(plan, data, result):
    """A side-by-side set (step 5.3): each part with its students beside it, the parts asked for combined when the
    request says so (only over parts with students, naming any left out), then the total last."""
    b, db = plan["breakdown"], data.db
    msg = lambda key, **f: say(db, f"{b.get('words') or b['set']}: {key}", **f)
    single = bool(plan["schools"])
    targets = [(s["name"], {s["id"]}) for s in plan["schools"]] or [(plan.get("scope_name") or plan["scope"], plan["members"])]
    value_heading, count_heading = plan["measures"][0].get("shown_as") or plan["measures"][0]["name"], msg("count")
    beside = "beside" in b["total"]                     # a second rate beside each part, labelled (terms.csv)
    headings = (value_heading, count_heading) + ((msg("beside heading"),) if beside else ())
    w = len(headings)
    result["columns"] = [msg("heading")] + [h if len(targets) == 1 else f"{name}, {h}" for name, _ in targets for h in headings]
    blank, unit = msg("blank"), unit_of(b["total"])
    rows = {}
    for band in b["bands"] + [b["total"]]:
        label = band["name"] if band is not b["total"] else msg("total")
        for name, ids in targets:
            second = part_figures(band["beside"], ids, data, single) if beside else None
            for i, (suffix, value, students) in enumerate(part_figures(band, ids, data, single)):
                row = rows.setdefault(label + suffix, [label + suffix] + [None] * (w * len(targets)))
                at = 1 + w * [n for n, _ in targets].index(name)
                row[at] = cell(value, unit) if value is not None else (blank if students == 0 else None)
                row[at + 1] = cell(students, "count") if students is not None else None
                if second and second[i][1] is not None:
                    row[at + 2] = cell(second[i][1], unit)
                small = plan.get("small_cohort") if b.get("small") and band is not b["total"] else None
                if small and students and students < small["threshold"]:       # owner decision 2026-12-04
                    result["warnings"].append(msg("small", part=label + suffix, school=name, count=f"{students:,}",
                                                  threshold=small["threshold"]))
    total_rows = [k for k in rows if k.startswith(msg("total"))]
    result["rows"] += [r for k, r in rows.items() if k not in total_rows]
    if b["combine"]:                                   # each kind of school on its own: one population each
        names = ", ".join(x["name"] for x in b["bands"])
        combined = {}
        for name, ids in targets:
            at = 1 + w * [n for n, _ in targets].index(name)
            sums = {}
            for band in b["bands"]:
                second = part_figures(band["beside"], ids, data, single) if beside else None
                for i, (suffix, v, n) in enumerate(part_figures(band, ids, data, single)):
                    top, bottom, left_out, top2 = sums.setdefault(suffix, [0, 0, [], 0])
                    if v is None or not n:
                        left_out.append(band["name"])
                    else:                               # pooled over the same students: each part's rate times its cohort
                        sums[suffix][:2] = [top + v * n, bottom + n]
                        got2 = second[i][1] if second else None     # missing is never zero: one missing part
                        sums[suffix][3] = None if top2 is None or got2 is None else top2 + got2 * n   # leaves it blank
            for suffix, (top, bottom, left_out, top2) in sums.items():
                row = combined.setdefault(suffix, [msg("combined", parts=names) + suffix] + [None] * (w * len(targets)))
                row[at:at + 2] = [cell(top / bottom, unit) if bottom else None, cell(bottom, "count") if bottom else None]
                if beside and bottom and top2 is not None:
                    row[at + 2] = cell(top2 / bottom, unit)
                if left_out and bottom:
                    result["notes"].append(msg("left out", who=name + suffix, parts=", ".join(left_out)))
        result["rows"] += list(combined.values())
    elif len(b["bands"]) > 1 and len(b["bands"]) < len(b["labels"]) and msg("not combined"):
        result["notes"].append(msg("not combined"))     # a set with fixed edges (income bands) says why
    if b["unknown"]:
        result["notes"].append(msg("unknown parts", asked=", ".join(b["unknown"])))
    result["rows"] += [rows[k] for k in total_rows]


def breakdown(plan, data, result):
    m, b = plan["measures"][0], plan["breakdown"]
    if b["stored_as"] == "side by side":
        return side_by_side(plan, data, result)
    units = [s["id"] for s in plan["schools"]] or None
    if b["stored_as"] == "rows":
        def part_values(code):
            return data.column(m["table"], m["column"], m["rows"], extra=dict(b["fixed"], **{b["column"]: code}), units=units)
        parts = [(label, part_values(code)) for code, label in b["parts"]]
        total = part_values(b["total"]) if b["total"] != "sum of parts" else None
    else:
        parts = [(label, data.column(m["table"], code, m["rows"], units=units)) for code, label in b["parts"]]
        total = data.column(m["table"], b["total"], m["rows"], units=units) if b["total"] != "sum of parts" else None
    targets = [(s["name"], {s["id"]}) for s in plan["schools"]] if units else [(plan["scope"], plan["members"])]
    result["columns"] = ["Category"] + [name for name, _ in targets]
    hidden = 0
    for label, values in parts:
        row = [label]
        for _, ids in targets:
            got = [values[u] for u in ids if values.get(u) is not None]
            row.append(cell(sum(got) if got else None, "count"))
        if all(c is None for c in row[1:]) and b["stored_as"] == "rows":
            hidden += 1                                 # IPEDS reports no row for a category with nothing in it
            continue
        result["rows"].append(row)
    if hidden:
        result["notes"].append(f"{hidden} categories have no row reported and are not shown.")
    if b.get("no_total"):                               # first and second majors across fields (owner order 2026-12-08)
        result["notes"].append(b["no_total"])
        return
    if b.get("untested") and total is not None:         # values the build did not test: a note only where they differ
        for name, ids in targets:
            k = 1 + [n for n, _ in targets].index(name)
            got = [r[k][0] for r in result["rows"] if r[k] is not None]
            whole = [total[u] for u in ids if total.get(u) is not None]
            if got and whole and abs(sum(got) - sum(whole)) > 1e-9:
                diff = sum(got) - sum(whole)
                result["notes"].append(say(data.db, "breakdown parts differ", school=name, year=m.get("period") or data.year,
                                           parts=f"{sum(got):,.0f}", total=f"{sum(whole):,.0f}", difference=f"{abs(diff):,.0f}",
                                           direction="more" if diff > 0 else "fewer"))
    total_row = ["Total"]
    for name, ids in targets:
        if total is not None:
            got = [total[u] for u in ids if total.get(u) is not None]
        else:
            got = [r[len(total_row)][0] for r in result["rows"] if r[len(total_row)] is not None]
        total_row.append(cell(sum(got) if got else None, "count"))
        if all(r[len(total_row) - 1] is None for r in result["rows"]) and total_row[-1] is not None:
            result["notes"].append(f"{name}: IPEDS does not collect this detail for this row, so only the total is shown.")
    result["rows"].append(total_row)
    if b["total"] == "sum of parts":
        result["notes"].append("The total is the sum of the categories shown.")


def topic(plan, data, result):
    t = plan["topic"]
    result["columns"] = ["Measure", "Latest period", "Years held", "Set up in this app"] if t["measures"] else []
    for m in t["measures"]:
        result["rows"].append([m["name"], m["period"], m.get("years_held") or "", "yes" if m["set_up"] == "yes" else "not yet"])


OPS = {"schools": schools, "rank": rank, "list": listing, "count_schools": count_schools, "group": group, "split": split,
       "school_vs_group": school_vs_group, "breakdown": breakdown, "define": topic, "data_exists": topic}


# ---- Change C (owner decisions 9.6 and 2026-12-02): looking around a field of study that comes back empty
LOOK_QUERIES = 3                                        # at most this many extra queries, each for every school asked


def look_around(plan, db, result):
    """For named schools whose figure is empty on a field of study (a CIPCODE row), look at the related rows the
    dictionary names, with at most three queries: the other series of the same family and the family total; the
    other award levels of the same field; and the latest earlier year with a figure. Found figures go in a message
    (numbers from these queries only) and become offers, best first, at most three. Nothing is swapped in."""
    if plan["operation"] != "schools" or plan.get("trend") or not plan["schools"]:
        return
    data, ids = Data(db), [s["id"] for s in plan["schools"]]
    m = next((m for m in plan["measures"] if m.get("column") and "CIPCODE" in {c.upper() for c in m["rows"] or {}}), None)
    if m is None or any(isinstance(c, tuple) for r in result["rows"] for c in r[1:]):
        return                                          # not a field of study, or some school has a figure
    rows = {c.upper(): str(v) for c, v in m["rows"].items()}
    code, table, col = rows.pop("CIPCODE"), m["table"], m["column"]
    parts = data.parts_of(table, "CIPCODE", code) or [code]
    info = lambda k: data.q('SELECT label, level, parent FROM dict_category_codes WHERE in_latest = \'yes\' AND "table" = ? '
                            'AND "column" = \'CIPCODE\' AND code = ?', table, k)
    field = lambda k: say(db, "field of study", label=(info(k) or [(k,)])[0][0], code=k)
    def query(where, args, by, codes, years=False):     # {(key, unitid): value}, only values above zero
        sql = (f'SELECT {by}, UNITID, SUM("{col}") FROM "{table}" WHERE {"year < ?" if years else "year = ?"} AND '
               f'UNITID IN ({",".join("?" * len(ids))}) AND CAST(CIPCODE AS TEXT) IN ({",".join("?" * len(codes))})'
               + "".join(f' AND CAST("{c}" AS TEXT) = ?' for c in where) + f" GROUP BY {by}, UNITID")
        return {(k, u): v for k, u, v in data.q(sql, data.year, *ids, *codes, *where.values(), *args) if v and v > 0}
    known = [(p, info(p)[0]) for p in parts if info(p)]  # a family part is its own family; a series names its parent
    family = sorted({p if lv == "family" else parent for p, (_, lv, parent) in known} - {None})
    near = [k for (k,) in data.q('SELECT code FROM dict_category_codes WHERE in_latest = \'yes\' AND "table" = ? AND '
                                 '"column" = \'CIPCODE\' AND level = \'series\' AND parent IN (%s)' % ",".join("?" * len(family)),
                                 table, *family) if k not in parts] + [f for f in family if f not in parts] if family else []
    found = {}
    if near:                                            # 1. the family's other series and its total
        found["family"] = query(rows, [], "CAST(CIPCODE AS TEXT)", near)
    if "AWLEVEL" in rows:                               # 2. the same field at the other award levels
        others = {c: v for c, v in rows.items() if c != "AWLEVEL"}
        part_levels = {k for (k,) in data.q("SELECT code FROM dict_category_codes WHERE in_latest = 'yes' AND \"table\" = ? AND "
                                            "\"column\" = 'AWLEVEL' AND role = 'part'", table)}   # never a total level
        found["levels"] = {k: v for k, v in query(others, [], "CAST(AWLEVEL AS TEXT)", parts).items()
                           if k[0] != rows["AWLEVEL"] and k[0] in part_levels}
    found["years"] = query(rows, [], "year", parts, years=True)   # 3. the latest earlier year with a figure
    def best(kind):                                     # key -> total over the schools, largest first
        tot = {}
        for (k, _), v in found.get(kind, {}).items():
            tot[k] = tot.get(k, 0) + v
        return sorted(tot, key=lambda k: -tot[k]) if kind != "years" else sorted(tot, reverse=True)
    n = lambda v: f"{v:,.0f}"
    pattern = (data.q("SELECT period FROM dict_measures WHERE UPPER(\"table\" || '.' || variable) = UPPER(?)", m["id"]) or
               [(None,)])[0][0] or (data.q('SELECT period FROM dict_year_meaning WHERE "table" = ?', table) or [(None,)])[0][0]
    def period(y):                                      # a release's period as the user names it ("2022-23"), and its
        from path.trend import calendar_years           # first calendar year, which picks that release in a request
        from path.request import fill_years
        years = sorted(calendar_years(fill_years(pattern, y))) or [y]
        return (f"{years[0]}-{years[-1] % 100:02d}" if len(years) > 1 else str(years[0])), years[0]
    lines, offers = [], []
    what = m.get("shown_as") or m["name"]
    level_name = lambda k: (data.q('SELECT label FROM dict_category_codes WHERE "table" = ? AND "column" = \'AWLEVEL\' AND code = ?',
                                   table, k) or [(k,)])[0][0]
    row_name = " + ".join(parts) if len(parts) > 1 else code
    for s in plan["schools"][:3]:
        bits = []
        fam = [(k, found["family"][(k, s["id"])]) for k in best("family") if (k, s["id"]) in found.get("family", {})][:3]
        if fam:
            bits.append(say(db, "look around family", figures="; ".join(f"{n(v)} under {field(k)}" for k, v in fam)))
        lev = [(k, found["levels"][(k, s["id"])]) for k in best("levels") if (k, s["id"]) in found.get("levels", {})][:3]
        if lev:
            bits.append(say(db, "look around levels", figures="; ".join(f"{n(v)} ({level_name(k)})" for k, v in lev)))
        yr = next(((k, found["years"][(k, s["id"])]) for k in best("years") if (k, s["id"]) in found["years"]), None)
        if yr:
            bits.append(say(db, "look around years", year=period(yr[0])[0], figure=n(yr[1])))
        head = say(db, "look around", school=s["name"], what=what, row=row_name, year=period(data.year)[0])
        lines.append(" ".join([head] + bits) if bits else say(db, "look around none", school=s["name"], row=row_name,
                                                                year=period(data.year)[0]))
    def offer(text, column=None, value=None, year=None):
        r = copy.deepcopy(plan["request"])
        for x in r["measures"]:
            if x["id"] == m["id"] and column:
                x["row"] = [c for c in x["row"] or [] if c["column"].upper() != column] + [dict(column=column, code=value)]
        if year:                                        # stated as the period it covers, which picks that release
            r["year"] = dict(r["year"], stated=period(year)[0], kind=None, span="one year", start=period(year)[1],
                             end=None, last=None, change=False)
        offers.append(dict(label=text, request=r))
    for kind in ("series", "family"):                    # the best other series, then the family total
        pick = [k for k in best("family") if (k in family) == (kind == "family")][:1]
        if pick:
            offer(say(db, "look around offer", what=field(pick[0])), "CIPCODE", pick[0])
    if best("levels"):
        offer(say(db, "look around offer", what=level_name(best("levels")[0])), "AWLEVEL", best("levels")[0])
    if best("years"):
        offer(say(db, "look around offer", what=period(best("years")[0])[0]), year=best("years")[0])
    result["look_around"] = dict(message=" ".join(lines), offers=offers[:LOOK_QUERIES])


# ---- First and second majors (owner order 2026-12-08)
def second_majors(plan, db, result):
    """An answer that counts first majors in one field or subject offers first and second majors when, for the same
    schools, years and rows, second majors would add at least the percent in terms.csv `second majors offer`. Not for
    all fields together, nor a breakdown by field: there second majors would count a double major twice."""
    request = plan.get("request") or {}
    if request.get("majors") or plan["operation"] not in ("schools", "rank", "group", "breakdown", "school_vs_group", "split"):
        return
    setting = lambda reading=None: db.execute("SELECT condition, statement FROM dict_terms WHERE kind = 'setting' AND term = ? AND "
                                              + ("reading = ?" if reading else "is_default = 'yes'"),
                                              ("majors",) + ((reading,) if reading else ())).fetchone()
    column, _, first = ((setting() or ("",))[0] or "").partition("=")
    second = ((setting("second") or ("",))[0] or "").partition("=")[2].strip()
    column, first = column.strip().upper(), first.strip()
    m = plan["measures"][0] if plan["measures"] else None
    if not column or not m or not m.get("column"):
        return
    rows = {k.upper(): str(v) for k, v in (m["rows"] or {}).items()}
    b = plan.get("breakdown")
    if b and b.get("stored_as") == "rows":
        if b["column"].upper() == "CIPCODE" or b["total"] in ("sum of parts", "parent"):
            return
        rows.update({k.upper(): str(v) for k, v in b["fixed"].items()}, **{b["column"].upper(): str(b["total"])})
    elif b:
        return
    if rows.get(column) != first or "CIPCODE" not in rows:
        return
    level = db.execute("SELECT level FROM dict_category_codes WHERE in_latest = 'yes' AND \"table\" = ? AND "
                       "\"column\" = 'CIPCODE' AND code = ?", (m["table"], rows["CIPCODE"])).fetchone()
    if not level or level[0] == "total":
        return
    units = [s["id"] for s in plan["schools"]] or (sorted(plan["members"]) if plan.get("members") is not None else None)
    sums = {first: 0, second: 0}
    for y in (plan.get("trend") or {}).get("years") or [None]:
        data = Data(db, y)
        for code in sums:
            sums[code] += sum(v for v in data.column(m["table"], m["column"], dict(rows, **{column: code}), units=units).values()
                              if v is not None)
    threshold, label = db.execute("SELECT condition, statement FROM dict_terms WHERE kind = 'setting' AND "
                                                "term = 'second majors offer' AND is_default = 'yes'").fetchone() or (None, None)
    least = float((threshold or "").partition(">=")[2] or "nan")
    if not label or sums[first] <= 0 or 100 * sums[second] / sums[first] < least:
        return
    r = copy.deepcopy(request)
    r["majors"] = "both"
    result["second_majors"] = dict(label=label.format(n=f"{sums[second]:,.0f}", p=f"{100 * sums[second] / sums[first]:.0f}"),
                                   request=r)
