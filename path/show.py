"""Step 6, Show: turn a plan and its rows into what the page displays. Code only.

"Interpreted as" is built from the dictionary's own wording (measure names, group definitions,
term and setting statements, periods), never written by the model, so nothing in it is invented.
"""
PHRASES = {"schools": "{measures} for {who}", "rank": "Rank {who} by {measures}, {order} first",
           "list": "List {who} that meet the conditions", "breakdown": "{measures} for {who}, broken down {set}",
           "group": "{measures} for {who}", "split": "{measures} for {who}, shown separately by {split}",
           "count_schools": "Count of {who}", "school_vs_group": "{measures}: {school} beside {who}",
           "define": "Definition", "data_exists": "What data exists on {topic}"}


def fmt(cell):
    """A figure as text. Percents stored by IPEDS are whole numbers; group rates carry decimals."""
    if cell is None:
        return "no value"
    if not isinstance(cell, tuple):
        return str(cell)
    value, unit = cell
    if isinstance(value, str):                          # a text value (a city, a name): shown as it is
        return value
    if unit == "percent":
        return f"{value:.1f}%" if value != int(value) else f"{int(value)}%"
    if unit in ("dollars", "average"):
        return f"${value:,.0f}"
    if unit == "ratio":
        return f"{value:g}"
    return f"{value:,.0f}" if float(value).is_integer() else f"{value:,.2f}"


def interpreted(plan):
    who = ", ".join(s["name"] for s in plan["schools"]) if plan["operation"] in ("schools", "breakdown") and plan["schools"] \
        else (plan["scope"] or "the schools named")
    names = list(dict.fromkeys((m.get("shown_as") or m["name"]) + "".join(f", {x}" for x in m.get("row_labels", []))
                               for m in plan["measures"]))
    trend = plan.get("trend")
    if trend and not trend["single"] and plan["operation"] in ("rank", "list"):   # ranked or listed by the change
        names = [f"the change in {n}" for n in names]
    text = PHRASES[plan["operation"]].format(
        measures=", ".join(names) or "schools", who=who, order=(plan["sort"] or {}).get("order", ""),
        set=" ".join([(plan["breakdown"] or {}).get("set", "").lower()] +
                     [f"({x})" for x in (plan["breakdown"] or {}).get("fixed_labels", [])]), split=plan["split"] or "",
        school=", ".join(s["name"] for s in plan["schools"]), topic=(plan["topic"] or {}).get("asked") or "the topic")
    periods = list(dict.fromkeys(m["period"] for m in plan["measures"] + [c["measure"] for c in plan["conditions"]]
                                 if m.get("period")))                   # a measure used only in a condition too
    if plan.get("trend"):                               # over several years: the first and last figure's periods
        years, by_year = plan["trend"]["years"], plan["trend"]["periods"]
        ends = [by_year.get(years[0]), by_year.get(years[-1])]
        if all(ends):
            periods = [(" and " if plan["trend"]["change"] else " to ").join(dict.fromkeys(ends))]
    if periods:
        text += f" ({'; '.join(periods)})"
    for c in plan["conditions"]:                        # a code: its IPEDS category and the year (step 5.2)
        text += (f"; where {c['measure']['name']} {'is' if c['comparison'] == '=' else 'is not'} "
                 f"\"{c['label']}\" (IPEDS code {c['value']}, {c['measure'].get('period') or 'latest year'})"
                 if c.get("label") and c["comparison"] in ("=", "!=") else
                 f"; where {c['measure']['name']} {c['comparison']} {c['value']}")
    return ". ".join([text] + [s.rstrip(".") for s in plan["statements"] if s]) + "."


def calculation(m):
    method = m.get("method")
    if method == "sum":
        return "Added up across the schools that reported a value; schools with no value are left out, not counted as zero."
    if method == "rate" or (m["rates"] and not m["column"]):
        r = m["rates"][0]
        if r["method"] == "weighted average":
            return f"Each school's {r['numerator']} weighted by its {r['denominator']}, summed, then divided by the summed weights."
        return f"{r['numerator']} summed across schools, divided by {r['denominator']} summed across the same schools."
    return "As reported by each school."


def definitions(plan):
    out = []
    for m in plan["measures"] + [c["measure"] for c in plan["conditions"]]:
        sources = [m["source"]] if m["source"] else []
        sources += sorted({r[k].partition(".")[0] for r in m["rates"] for k in ("numerator", "denominator")}) if m.get("method") == "rate" or not m["column"] else []
        out.append(dict(measure=m["name"], scope=plan["scope"] or ", ".join(s["name"] for s in plan["schools"]),
                        period=f"{m['period']} ({m['period_kind']})", definition=(m["definition"] or "")[:600],
                        calculation=calculation(m), sources=", ".join(sources), notes=" ".join(plan["word_notes"])))
    return out


def topic_message(plan):
    t = plan["topic"]
    if t["outside"]:                                    # "IPEDS does not collect this": only from the outside-IPEDS table
        return t.get("say") or t["outside"]["say"]
    if plan["operation"] == "define" and t.get("explained") and not t["measures"]:
        return "\n\n".join(t["explained"])
    if not t["measures"]:                               # nothing matched: "not found", with the closest matches
        return t.get("not_found") or ""
    if plan["operation"] == "define":                   # the order of sources: concepts, glossary, then measures
        return "\n\n".join(t.get("explained", []) +       # a measure: its definition, period, year rule and breaks
                           [" ".join([f"**{m['name']}** ({m['period']}): {m['definition']}", m.get("caveat") or ""] +
                                     m.get("breaks", [])).strip() for m in t["measures"]])
    ready = [m for m in t["measures"] if m["set_up"] == "yes" and not m.get("retired")]
    if ready:
        return ("Yes. This app has: " + "; ".join(f"{m['name']} ({m.get('years_held') or m['period']})" for m in ready)
                + ".")
    gone = [m["retired"] for m in t["measures"] if m.get("retired")]   # collected once, no longer: the "retired" message
    if gone and len(gone) == len(t["measures"]):
        return " ".join(gone)
    still = "; ".join(m["name"] for m in t["measures"] if not m.get("retired"))
    return " ".join(["IPEDS collects this, but it is not set up in this app yet: " + still + "."] + gone)


def bars(plan, result):
    """A bar chart for a comparison in one year: one bar per row for every column of figures, drawn only when the
    columns share a unit, so the chart shows everything in its table (owner order 2026-12-09). A row with no value
    keeps its place and is labelled "no value"; fewer than two figures make no chart."""
    trend = plan.get("trend")
    if (trend and not trend["single"]) or plan["operation"] not in ("schools", "rank", "split", "school_vs_group", "breakdown"):
        return None
    if plan["operation"] == "schools" and len(result["rows"]) < 2:   # one school: its figures are the table
        return None
    rows = result["rows"]
    if plan["operation"] == "breakdown":                # the categories, without the total
        rows = [r for r in rows if r[0] != "Total"]
    name = 1 if plan["operation"] == "rank" else 0
    number = lambda c: isinstance(c, tuple) and not isinstance(c[0], str)
    figures = [i for i in range(1, len(result["columns"])) if i != name and any(number(r[i]) for r in rows)]
    units = {r[i][1] for r in rows for i in figures if number(r[i])}
    if not figures or len(units) != 1 or sum(number(r[i]) for r in rows for i in figures) < 2:
        return None
    if any(not number(c) and c is not None for r in rows for i, c in enumerate(r) if i in figures):
        return None                                     # a word among the figures: the table alone
    label = lambda r: str(r[name]) + (f", {r[1]}" if plan["operation"] in ("split", "school_vs_group")
                                      and len(plan["measures"]) > 1 else "")
    return dict(kind="bar", x=result["columns"][name] or "Name", series=[result["columns"][i] for i in figures],
                unit=units.pop(), points=[(label(r), result["columns"][i], r[i][0] if number(r[i]) else None)
                                          for r in rows for i in figures])


def enough(chart):
    """None when there is too little to chart: fewer than two figures, or a trend with fewer than two years held."""
    if not chart:
        return None
    held = [(c, v) for c, _, v in chart["points"] if v is not None]
    if len(held) < 2 or (chart["kind"] == "line" and len({c for c, _ in held}) < 2):
        return None
    return chart


def chart_title(plan, chart):
    """What the chart shows, said above it: the measure, the schools or group, and the period (owner order
    2026-12-09). More than three schools are counted here; the bars or the legend name each one."""
    held = list((plan.get("breakdown") or {}).get("fixed_labels") or [])   # the field, the major: what the rows count
    what = "; ".join(dict.fromkeys((m.get("shown_as") or m["name"]) + "".join(f", {x}" for x in m.get("row_labels", []) + held)
                                   for m in plan["measures"]))
    schools = [s["name"] for s in plan["schools"]]
    who = (", ".join(schools) if len(schools) <= 3 else f"{len(schools)} schools") if schools else (plan.get("scope") or "")
    t = plan.get("trend")
    if t and not t["single"]:                           # the years as the chart labels them
        years = list(dict.fromkeys(c for c, _, _ in chart["points"]))
        period = f"{years[0]} to {years[-1]}"
    else:
        period = (t["periods"].get(t["years"][0]) if t else (plan["measures"][0].get("period") if plan["measures"] else "")) or ""
    return " | ".join(x for x in (what, who, period) if x)


def tile(plan, result, page):
    """The single-number tile: when the answer is one figure, the figure, its label, the school or group, and the
    period, shown large above the table. None otherwise."""
    rows, columns = result["rows"], result["columns"]
    if len(rows) != 1 or (plan.get("trend") and not plan["trend"]["single"]):
        return None
    op = plan["operation"]
    if op in ("schools",) and len(columns) == 2:
        label, value, who = columns[1], rows[0][1], rows[0][0]
    elif op == "group" and len(plan["measures"]) == 1:
        label, value, who = rows[0][0], rows[0][1], plan["scope"]
    elif op == "count_schools":
        label, value, who = columns[1], rows[0][1], rows[0][0]
    else:
        return None
    if not isinstance(value, tuple):                    # a missing value or a word is not a tile
        return None
    m = plan["measures"][0] if plan["measures"] else None
    period = (plan["trend"]["periods"].get(plan["trend"]["years"][0]) if plan.get("trend") else (m or {}).get("period")) or ""
    return dict(value=fmt(value), label=str(label), who=str(who or ""), period=period)


def release_label(release):
    """'IPEDS 2024-25 release (provisional)' from {release, status}."""
    name = release["release"].rsplit("_", 1)[0].replace("_", " ")
    return f"{name} release ({release['status']})"


def render(plan, result, release):
    """Everything the page shows for one answer. `release` is {year, release, status} for the year shown."""
    warnings = []
    if isinstance(release, str):                        # older callers pass the release name only
        release = dict(year=None, release=release, status="provisional" if "Provisional" in release else "final")
    if release["status"] == "provisional":
        warnings.append(f"These figures come from the {release_label(release)}, which is provisional and may change.")
    if result["missing"]:
        warnings.append("Some values are missing. See the data status; missing values are never counted as zero.")
    warnings += result["warnings"] + plan["caveats"]
    page = dict(kind="answer", interpreted=interpreted(plan), warnings=warnings, notes=result["notes"],
                table=dict(columns=result["columns"], rows=[[fmt(c) for c in row] for row in result["rows"]]),
                counts=dict(columns=result["counts_columns"], rows=[[fmt(c) for c in row] for row in result["counts"]]),
                status=result["missing"], definitions=definitions(plan), message=None,
                data_release=f"Figures from the {release_label(release)}.", chart=enough(result.get("chart") or bars(plan, result)),
                offers=[o["label"] for o in plan.get("offers") or []])
    if page["chart"]:
        page["chart"] = dict(page["chart"], title=chart_title(plan, page["chart"]))
    page["tile"] = tile(plan, result, page)
    page["operation"] = plan["operation"]
    if plan.get("trend") and plan["trend"]["single"]:   # one earlier year: its own release
        y = plan["trend"]["years"][0]
        page["data_release"] = f"Figures from the IPEDS {y}-{(y + 1) % 100:02d} release."
    elif plan.get("trend"):                             # each year's figure comes from its own release
        years = plan["trend"]["years"]
        page["data_release"] = (f"Figures from the IPEDS releases {years[0]}-{(years[0] + 1) % 100:02d} to "
                                f"{years[-1]}-{(years[-1] + 1) % 100:02d}; each year's figure comes from the release in "
                                "which it is the current year.")
    if plan["operation"] in ("define", "data_exists"):
        page["message"] = topic_message(plan)
    return page
