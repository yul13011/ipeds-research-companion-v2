"""Step 4, Resolve and check. Code only.

Turns the model's reply into one of these outcomes:
    ready         a plan that fetch can run
    clarify       a question with option buttons; each option is a complete request
    picker        a school name the user needs to choose
    decline       the app cannot do this; says what was missing (logged)
    wrong_reading the model named something that was not on its shortlist (logged)
    failure       no usable reply from the model (logged)

Every rule comes from a dictionary table: term readings and defaults, default rows, rate rows,
breakdown sets, school groups and settings. Nothing here reads the user's wording.
"""
import copy
import itertools
import json
import re

from path import shortlist as sl
from path import trend
from path.request import by_year, fill_years, is_trend, used_ids

CLOSEST_MATCHES = 3                 # how many of the best shortlisted measures a "not found" answer names


class Dictionary:
    """Read-only lookups into the dictionary tables and the directory, for one question."""

    def __init__(self, db, db_path):
        self.db, self.db_path = db, db_path
        self.year = db.execute("SELECT MAX(year) FROM directory").fetchone()[0]

    def q(self, sql, *args):
        return self.db.execute(sql, args).fetchall()

    def one(self, sql, *args):
        rows = self.q(sql, *args)
        return rows[0] if rows else None

    def setting(self, term, reading=None):
        sql = "SELECT condition, statement FROM dict_terms WHERE kind='setting' AND term=? AND "
        row = self.one(sql + "reading=?", term, reading) if reading else self.one(sql + "is_default='yes'", term)
        return row or (None, None)

    def members(self, group):
        return {u for (u,) in self.q("SELECT unitid FROM group_membership WHERE group_name=? AND year=?", group, self.year)}

    def name(self, unitid):
        """Today's name; for a school no longer in IPEDS, its last name."""
        row = self.one("SELECT INSTNM FROM directory WHERE UNITID=? AND year<=? ORDER BY year DESC", unitid, self.year)
        return row[0] if row else str(unitid)


def first_present(*layers):
    """The precedence rule. A value can come from several places; the first layer that has it wins:
        1. what the user stated (the request itself)
        2. a reading the user chose for a term
        3. values already decided, carried over when a summary measure switches to its detailed one
        4. a dictionary default, which only fills what is still empty
    Each layer is {key: value}. Every place in resolve that merges values uses this function."""
    out = {}
    for layer in layers:
        for key, value in (layer or {}).items():
            out.setdefault(key.upper() if isinstance(key, str) else key, value)
    return out


def rows_of(m):
    return {p["column"].upper(): p["code"] for p in m.get("row") or []}


def as_row(layer):
    return [dict(column=k, code=str(v)) for k, v in layer.items()]


def outcome(kind, **parts):
    return dict(kind=kind, **parts)


class _Blank(dict):
    def __missing__(self, key):
        return ""


def say(d, key, **fields):
    """A message to the user, written from the "message" rows of terms.csv."""
    return (d.setting("message", key)[1] or "").format_map(_Blank(fields)).strip()


def decline(d, key, request=None, wanted="", closest=None, pointer=None, log=None, **fields):
    """A decline, by kind (`key`, a "message" row). `closest` is {"text", "request"}: an alternative built from the
    request in hand, offered after the message and stored for "what can you show instead?". The model's own words,
    if any, go to `log` and are never shown."""
    message = say(d, key, **fields)
    if key == "years" and not pointer:                  # where other years can be found: the outside-IPEDS row the
        row = d.one("SELECT pointer FROM dict_outside_ipeds WHERE checked_by_code = 'years'")   # code checks itself
        pointer = row[0] if row else None
    if pointer:
        message += " " + say(d, "not collected source", pointer=pointer)
    if closest and closest.get("text"):
        message += " " + say(d, "instead", closest=closest["text"])
    return outcome("decline", message=message, missing=key, request=request, wanted=wanted, closest=closest,
                   pointer=pointer, reason=message, log=log)


def retired(d, measure_id):
    """For a variable IPEDS no longer collects: {first, last, after} for the "retired" messages (release years, and the
    successor sentence), from measure_years and the approved rows of measure_history.csv. None if it is still collected."""
    years = [y for (y,) in d.q("SELECT year FROM measure_years WHERE measure = ? ORDER BY year", measure_id)]
    if not years or years[-1] >= d.year:
        return None
    then = lambda y: f"{y}-{(y + 1) % 100:02d}"
    successor = d.one("SELECT m.shown_name, h.status FROM dict_measure_history h JOIN dict_measures m "
                      "ON m.\"table\" || '.' || m.variable = h.measure WHERE "
                      "UPPER(h.earlier_table || '.' || h.earlier_variable) = UPPER(?) AND h.status <> 'rejected' "
                      "ORDER BY h.status = 'in use' DESC", measure_id)   # a rejected match is no successor
    if successor and successor[1] != "in use":          # a successor waiting for the owner's review: say neither
        after = ""
    else:
        after = say(d, "retired replaced", successor=successor[0]) if successor else say(d, "retired gone")
    one = " one year" if years[0] == years[-1] else ""   # the message for a single release
    return dict(first=then(years[0]), last=then(years[-1]), after=after, one=one)


def label_of(request, d, names):
    """How a request's measures are named in a message: the reading the user chose, or the measures themselves."""
    for r in request.get("readings") or []:
        row = d.one("SELECT COUNT(*) FROM dict_terms WHERE term=? AND reading=? AND kind='measure'", r["term"], r["reading"])
        if row and row[0] > 1:
            return r["reading"].lower()
    names = list(dict.fromkeys(names))
    if len(names) <= 2:
        return " and ".join(names)
    return f"{names[0]} and {len(names) - 1} other figures"


def without(request, **changes):
    r = copy.deepcopy(request)
    r.update(changes)
    return r


def closest_matches(short):
    names = [m["name"] for m in (short or {}).get("measures", []) if m.get("set_up")][:CLOSEST_MATCHES]
    return "; ".join(names)


def model_decline(reply, short, d, previous=None):
    """A decline from the model. The kind decides the message; the model's own explanation goes to the log only.
    "IPEDS does not collect this" needs an outside-IPEDS row; any other "not in IPEDS" becomes "not found"."""
    x, request = reply["decline"], reply.get("request")
    log = dict(reason=x.get("reason"), wanted=x.get("wanted"), closest=x.get("closest"), missing=x.get("missing"))
    unnamed = [i for i, s in enumerate((request or {}).get("schools") or []) if s["id"] is None and s.get("name")]
    if unnamed:                                         # a school the user named that no listed school clearly is
        s = request["schools"][unnamed[0]]
        return outcome("picker", name=s["name"], index=unnamed[0], request=request, candidates=picker_names(s["name"], d),
                       log=log)
    missing = x.get("missing")
    if request and any(p["column"].upper() == "CIPCODE" and d.one('SELECT 1 FROM dict_category_codes WHERE "table" = ? AND '
                                                                   "field IS NOT NULL", m["id"].partition(".")[0])
                       for m in request["measures"] for p in m["row"]):
        return dict(resolve_request(request, d, short), log=log)   # a field on a table that counts only some fields
    if request and missing == "years" and request["measures"]:
        got = resolve_request(request, d, short)        # the app's own year check: answers what it can, or says why not
        return dict(got, log=log) if got["kind"] != "ready" else got
    if request and missing == "measure" and request["measures"] and all(
            (d.one("SELECT in_first_version FROM dict_measures WHERE \"table\" || '.' || variable = ?", m["id"]) or ("",))[0] != "yes"
            for m in request["measures"] if not m["id"].startswith("rate:")):
        got = resolve_request(request, d, short)        # every measure it found is collected but not set up
        if got["kind"] == "decline":
            return dict(got, log=log)
    topic = (request or {}).get("topic")
    outside = d.one("SELECT what_to_say, pointer FROM dict_outside_ipeds WHERE topic=?", topic) if topic else None
    if outside and request["measures"] and request["operation"] not in ("define", "data_exists"):
        got = resolve_request(request, d, short)        # the outside row covers only its part: answer the rest
        if got["kind"] == "ready":
            return dict(got, log=log)
    if outside:
        instead = d.one("SELECT instead FROM dict_outside_ipeds WHERE topic=?", topic)
        closest = None
        if instead and instead[0] and request and request["measures"]:      # the row offers an alternative (years held)
            latest = dict(request["year"], span=None, start=None, end=None, last=None, change=False, kind="latest", stated=None)
            closest = dict(text=instead[0], request=without(request, year=latest, topic=None))
        return decline(d, "not collected", request, say=outside[0], pointer=outside[1], log=log, closest=closest)
    if request and missing == "group" and request["schools"] and request["measures"]:   # the schools named can still be
        op = request["operation"]                                                     # answered: answer them and say
        part = without(request, groups=[], peers_of=None,                             # the group is not available, as
                       operation="schools" if op in ("school_vs_group", "group", "rank", "list") else op)   # an outside
        group = request["groups"][0] if request["groups"] else say(d, "that group")                   # topic's rest is (step 5.3);
        ids = lambda r: ({m["id"] for m in r["measures"]}, {s["id"] for s in r["schools"]})   # asked again, once the
        if previous and previous.get("measures") is not None and ids(previous) == ids(part):  # schools were shown: the
            return outcome("clarify", question=say(d, "group not available, name the schools", group=group,  # offer
                           schools=" and ".join(d.name(s["id"]) for s in part["schools"])),             # alone
                           options=[], request=part, log=log, asks="schools")                  # (owner order 2026-12-05)
        got = resolve_request(part, d, short)
        if got["kind"] == "ready":
            got["plan"]["statements"].append(say(d, "group not available, schools shown", group=group))
            return dict(got, log=log)
    if request and missing == "group" and request["groups"]:
        got = resolve_request(request, d, short)        # the group's own entry says why it is not available
        if got["kind"] == "decline":
            return dict(got, log=log)
        if request["measures"]:
            return decline(d, "group", request, log=log, closest=dict(text="the same figure for all U.S. schools",
                                                                      request=without(request, groups=[])))
    if request and missing == "breakdown" and request["breakdown"] and request["measures"]:
        return decline(d, "breakdown", request, log=log, closest=dict(text="the figure without the breakdown",
                                                                      request=without(request, breakdown=None)))
    if missing in ("calculation", "not a data question", "other"):
        return decline(d, missing, request, log=log)
    if missing == "years":
        return decline(d, "other", request, log=log)
    matches = closest_matches(short)                    # measure, not in IPEDS without an outside row, anything else
    message_closest = dict(text=None, matches=matches)
    out = decline(d, "not found", request, log=log, closest=message_closest)
    if matches:
        out["message"] += " " + say(d, "closest matches", matches=matches)
    out["search_miss"] = True
    return out


def open_offers(state):
    """Every offer the last turn made, numbered in this order for the model and for "yes" or "the second one"
    (change A): the options of a clarifying question, the buttons under an answer, and a decline's "instead"."""
    out = [dict(label=o["label"], request=o["request"]) for o in state.get("pending") or []]
    out += [dict(label=o["label"], request=o["request"]) for o in state.get("offers") or []]
    closest = (state.get("last_decline") or {}).get("closest") or {}
    if closest.get("request"):
        out.append(dict(label=closest.get("text") or "", request=closest["request"]))
    return out


def resolve(reply, short, state, db, db_path):
    """`state` holds the conversation: "history" (earlier requests, oldest first), the offers open, and "turns"."""
    d = Dictionary(db, db_path)
    if reply is None:
        return outcome("failure", message=say(d, "could not read"))
    if reply.get("unknown_tags"):                       # a tag that was not on this question's shortlist
        return outcome("wrong_reading", message=say(d, "could not read"), detail={"tags not on the shortlist": reply["unknown_tags"]})
    kind = reply["kind"]
    history = state.get("history") or []
    if kind == "decline":
        bad = off_shortlist(reply["request"], short) if reply.get("request") else None
        if bad:
            return outcome("wrong_reading", message=say(d, "could not read"), detail=bad)
        missing = (reply.get("decline") or {}).get("missing")
        if reply.get("request") and missing in ("not a data question", "other") and no_figure(reply["request"], d):
            return no_measure(reply["request"], d)      # "tell me about Stanford": ask which figure (P3)
        memory = state.get("memory") or []
        return model_decline(reply, short, d, previous=memory[-1].get("request") if memory else None)
    if kind == "several":                               # two or three requests in one message, answered together
        bad = next((b for b in (off_shortlist(r, short) for r in reply["several"]) if b), None)
        if bad:
            return outcome("wrong_reading", message=say(d, "could not read"), detail=bad)
        return outcome("many", outcomes=[resolve_request(r, d, short, new_question=True) for r in reply["several"]])
    if kind == "answer_about":                          # "is that a total?", "why not?", "where can I find that?" (change B)
        return answer_about(state, d)
    if kind == "choose":                                # "yes", "the second one": exactly the request that was offered
        offers = open_offers(state)
        picked = [offers[i]["request"] for i in reply["chosen"] if 0 <= i < len(offers)]
        memory = state.get("memory") or []
        if not picked and memory and memory[-1].get("asks") == "schools":   # "yes" to "name the schools": ask which
            last = memory[-1]["request"] or {}                                # (owner decision 2026-12-06)
            return outcome("clarify", question=say(d, "which schools", schools=" and ".join(
                d.name(s["id"]) for s in last.get("schools") or [])), options=[], request=last, asks="schools")
        if not picked:                                  # "both", "the second" with no offer open: ask what is meant
            return outcome("clarify", question=say(d, "what do you mean"), options=[])
        results = [resolve_request(r, d, None) for r in picked]       # offers were checked when they were made
        return results[0] if len(results) == 1 else outcome("many", outcomes=results)
    if kind == "options":
        good = [o for o in reply["options"] if not off_shortlist(o["request"], short)]
        if not good:
            return outcome("wrong_reading", message=say(d, "could not read"), detail=off_shortlist(reply["options"][0]["request"], short))
        return outcome("clarify", question="Which did you mean?", options=with_default(good, d))
    request = reply["request"]                         # change A: always the complete request, never an edit
    if (not has_figure(request, d) and is_trend(request["year"])) or no_figure(request, d):
        return no_measure(request, d)                   # no figure at all: ask which
    out = resolve_request(request, d, short, new_question=kind == "request")
    if out["kind"] == "ready":
        memory = state.get("memory") or []
        keep_scope(request, out["plan"], (memory[-1].get("request") if memory else None), d)
    if out["kind"] == "clarify" and "request" not in out:
        out["request"] = request                        # kept as the previous request while the question is open
    return out


def add_to_which(request, d, short):
    """Schools added with no group or list to add them to: ask which group, offering the shortlist's groups."""
    op = "list" if request["operation"] == "schools" else request["operation"]
    names = " and ".join(d.name(u) for u in request["plus_schools"])
    options = [dict(label=g["name"], request=without(request, operation=op, groups=[g["name"]]))
               for g in (short or {}).get("groups") or []]
    return outcome("clarify", question=say(d, "add to which group", schools=names), options=options, request=request)


def with_default(options, d):
    """Owner decision 2026-11-25: when the app asks which reading of a term is meant, the term's default is always one
    of the options. Options that read one term (by their readings or their measures) without its default get it first."""
    terms = {}
    for o in options:
        r = o["request"]
        found = {x["term"]: x["reading"] for x in r["readings"]}
        for m in r["measures"]:
            for term, reading in d.q("SELECT term, reading FROM dict_terms WHERE UPPER(measure) = UPPER(?) AND kind = 'measure' "
                                     "AND status = 'in use'", m["id"]):
                found.setdefault(term, reading)
        for term, reading in found.items():
            terms.setdefault(term, set()).add(reading)
    out = list(options)
    for term, readings in terms.items():
        default = d.one("SELECT reading, shown_as FROM dict_terms WHERE term = ? AND kind = 'measure' AND is_default = 'yes' "
                        "AND status = 'in use' ORDER BY rowid", term)
        if len(readings) > 1 and default and default[0] not in readings:
            first = next(o for o in options if term in {x["term"] for x in o["request"]["readings"]} or any(
                d.one("SELECT 1 FROM dict_terms WHERE term = ? AND UPPER(measure) = UPPER(?)", term, m["id"])
                for m in o["request"]["measures"]))
            out.insert(0, dict(label=default[1] or default[0], request=with_reading(without(first["request"], measures=[]),
                                                                                  d, term, default[0])))
    return out


def no_measure(request, d):
    """Owner decision 2026-11-25: a trend that names no figure, with none in the conversation, asks which, offering the
    figures in terms.csv `figures to offer`. (With a figure in the conversation the model now writes it into the
    complete request itself: change A.)"""
    op = request["operation"] if request["operation"] in trend.OPERATIONS else \
        ("schools" if request["schools"] and not request["groups"] else "group")
    options = []
    for label, measure in d.q("SELECT reading, measure FROM dict_terms WHERE term = 'figures to offer' AND status = 'in use' "
                              "ORDER BY rowid"):
        r = without(request, operation=op, measures=[dict(id=measure, row=[])])
        term = d.one("SELECT term, reading FROM dict_terms WHERE UPPER(measure) = UPPER(?) AND kind = 'measure' "
                     "AND is_default = 'yes' AND status = 'in use'", measure)
        options.append(dict(label=label, request=with_reading(r, d, term[0], term[1]) if term else r))
    return outcome("clarify", question=say(d, "which figure"), options=options, request=request)


def answer_about(state, d):
    """Change B: a question about the last answer or decline. The model's own short reply (`say`) is checked and shown
    by answer.py; this is what the page shows when it is dropped: the last decline's message, or what the last answer
    showed ("Interpreted as")."""
    last = state.get("last_decline")
    if last:
        return outcome("about", message=last["message"])
    memory = state.get("memory") or []
    if memory and memory[-1].get("text"):
        return outcome("about", message=say(d, "about fallback", text=memory[-1]["text"]))
    return outcome("about", message=say(d, "why none"))


TOPIC_MEASURES = 15                                     # measures listed for a broad topic (define, data_exists)


def typed_unitid(name, d):
    """A school name that is a UNITID in the directory (the user typed "151786"): that school (owner decision
    2026-12-02)."""
    name = (name or "").strip()
    return int(name) if name.isdigit() and d.one("SELECT 1 FROM directory WHERE UNITID = ?", int(name)) else None


SCOPE_OPERATIONS = ("schools", "group", "school_vs_group")


def keep_scope(request, plan, previous, d):
    """Owner decision 2026-12-02 (no merging): when a follow-up's request drops schools of the last request, or all of
    its groups, on a related question (a school, group or figure in common), the model's reading stands and the app
    offers to put them back ("Keep Front Range Community College in the comparison"). A group the follow-up replaced
    with another is not offered: groups narrow each other, so adding it back would undo the change."""
    if not previous or not (previous.get("schools") or previous.get("groups")):
        return
    have = {s["id"] for s in request["schools"] + plan["request"]["schools"] if s.get("id")} | \
        set(request.get("plus_schools") or [])
    before = [s for s in previous.get("schools") or [] if s.get("id")]
    gone = [s for s in before if s["id"] not in have]
    groups = [] if request["groups"] else list(previous.get("groups") or [])
    shared = (have & {s["id"] for s in before}) or (set(request["groups"]) & set(previous.get("groups") or [])) or \
        ({m["id"] for m in request["measures"]} & {m["id"] for m in previous.get("measures") or []})
    ops = (request["operation"], previous.get("operation"))
    if not (gone or groups) or not shared or not (set(ops) <= set(SCOPE_OPERATIONS) or ops[0] == ops[1]):
        return
    back = copy.deepcopy(request)
    back["schools"] += [dict(name=s["name"], id=s["id"]) for s in gone]
    back["groups"] += groups
    if set(ops) <= set(SCOPE_OPERATIONS):
        back["operation"] = "school_vs_group" if back["schools"] and back["groups"] else \
            "schools" if back["schools"] else "group"
    names = [d.name(s["id"]) for s in gone] + groups
    plan.setdefault("offers", []).append(dict(label=say(d, "keep in comparison", names=" and ".join(names)), request=back))


def has_figure(request, d):
    """A measure, or a reading that names measures (its T tag brings them in: fill_reading) (P4)."""
    return bool(request["measures"]) or any(x[1] == "measure" and x[2] for r in request["readings"]
                                            for x in term_readings(d, r["term"]) if x[0] == r["reading"])


def no_figure(request, d):
    """A school or group named with no figure at all ("tell me about Stanford"): the app asks which figure (P3)."""
    return not has_figure(request, d) and (request["schools"] or request["groups"]) and \
        all(s["id"] for s in request["schools"]) and \
        request["operation"] not in ("define", "data_exists", "count_schools", "list")   # an unclear school: the picker


def off_shortlist(request, short, earlier=()):
    """Whatever the request names that was not on the shortlist shown to the model, or None. `earlier`: requests of
    earlier turns, whose IDs an edit may keep without naming them again (owner decision 2026-11-25)."""
    if short is None:
        return None
    have, used = sl.ids(short), used_ids(request)
    for r in earlier:
        for k, v in used_ids(r).items():
            have.setdefault(k, set()).update(v)
    bad = {k: sorted(map(str, used[k] - have[k])) for k in used if used[k] - have[k]}
    return bad or None


def resolve_request(request, d, short, new_question=False, earlier=()):
    """Check one request against the shortlist and the dictionary, and build the plan."""
    bad = off_shortlist(request, short, earlier)
    if bad:
        return outcome("wrong_reading", message=say(d, "could not read"), detail=bad, request=request)
    if request.get("plus_schools") and (not request["groups"] or (request["operation"] == "schools" and not request["schools"])):
        return add_to_which(request, d, short)          # nothing to add the schools to (owner decision 2026-11-26)
    request = shared_abbreviations(request, d)
    request, main_campuses = main_campus(request, d)   # a multi-campus name: its main campus (owner decision 9.11)
    direct = {tuple(sl.words(n)): int(u) for n, u in d.q("SELECT nickname, unitid FROM dict_school_nicknames WHERE kind = 'direct'")}
    known = lambda s: direct.get(tuple(sl.words(s["name"]))) or typed_unitid(s["name"], d)
    if any((s["id"] is None and known(s)) or typed_unitid(s["name"], d) for s in request["schools"]):
        request = copy.deepcopy(request)                # a nickname that means one school, or a UNITID the user typed,
        for s in request["schools"]:                    # resolves without asking; a typed UNITID wins over any tag
            if typed_unitid(s["name"], d):              # (prompt audit 2026-12-02: a rule moved out of the prompt)
                s["id"] = typed_unitid(s["name"], d)
            elif s["id"] is None and known(s):
                s["id"] = known(s)
    for i, s in enumerate(request["schools"]):
        if s["id"] is None:
            return outcome("picker", name=s["name"], index=i, request=request, candidates=picker_names(s["name"], d))
    ask = (state_or_school(request, d) or system_or_school(request, d, short)) if new_question else None
    if ask:
        return ask
    request = parts_as_rows(one_code_subjects(request, d), d)
    if request["breakdown"] and len(request["measures"]) > 1 and request["operation"] in ("schools", "group", "breakdown"):
        names = [(d.one("SELECT shown_name FROM dict_measures WHERE \"table\" || '.' || variable = ?", m["id"]) or (m["id"],))[0]
                 for m in request["measures"]]
        outcomes = [resolve_request(dict(request, measures=[m]), d, short, earlier=earlier) for m in request["measures"]]
        seen, kept = set(), []                          # one page per measure broken down (owner order 2026-12-09);
        for name, got in zip(names, outcomes):          # two measures one breakdown already covers (net price,
            plan_ = got.get("plan") or {}               # private and public, by family income) make one page
            key = json.dumps([[(m.get("name"), m.get("row_labels"), m.get("row")) for m in plan_.get("measures") or []],
                              (plan_.get("breakdown") or {}).get("set"),
                              [s["id"] for s in plan_.get("schools") or []]]) if got["kind"] == "ready" else id(got)
            if key not in seen:
                seen.add(key)
                kept.append((name, got))
        if len(kept) == 1:
            return kept[0][1]
        return outcome("many", split="measures", names=[n for n, _ in kept], outcomes=[o for _, o in kept])
    request = copy.deepcopy(request)
    if request["operation"] in ("define", "data_exists"):   # a broad topic lists at most this many measures (prompt
        request["measures"] = request["measures"][:TOPIC_MEASURES]   # audit 2026-12-02: a rule moved out of the prompt)
    years_shown(request)
    op = request["operation"]
    plan = dict(operation=op, request=request, measures=[], schools=[dict(id=s["id"], name=d.name(s["id"])) for s in request["schools"]],
                members=None, scope=None, conditions=[], breakdown=None, split=None, sort=None, guard=None,
                statements=[], caveats=[], word_notes=[], topic=None, small_cohort=None)
    for name, unitid in main_campuses:                  # said in "Interpreted as", the other campuses offered
        plan["statements"].append(say(d, "main campus", name=name, school=d.name(unitid)))
        for c in other_campuses(name, unitid, d)[:SCHOOL_OPTIONS]:
            other = copy.deepcopy(request)
            for s in other["schools"]:
                if s["id"] == unitid:
                    s.update(id=c["id"], name=c["name"])
            plan.setdefault("offers", []).append(dict(label=c["name"], request=other))
    if op in ("define", "data_exists"):
        return topic_plan(plan, request, d, short)
    stop = field_rows(request, d) or apply_readings(request, d, plan)   # a field a table does not count; 1 and 2:
    if stop:                                                           # stated values, then chosen readings
        return stop
    majors(request, d, plan)                            # first majors, second, or both (owner order 2026-12-08)
    own_columns(request, d)                             # an earlier-year column: its own column, in its year
    if request["breakdown"]:
        switch_to_detail(request, d, plan)              # 3: carries over every row, level and reading decided
    for step in (scope, level_defaults):                # 4: defaults fill what is still empty
        stop = step(request, d, plan)
        if stop:
            return stop
    not_set_up, no_years, gone = [], [], []
    for m in request["measures"]:
        got = measure(m, d, request["year"], trend=by_year(request["year"]))
        if got["kind"] == "need_row":
            return row_question(request, m, got)
        if got["kind"] == "not_set_up":
            not_set_up.append(got)
            continue
        if got["kind"] == "retired":
            gone.append(got)
            continue
        if got["kind"] == "row_choice":                 # a category column named as the figure
            if any(x["id"] != m["id"] and x["id"].partition(".")[0] == got["table"] for x in request["measures"]):
                continue                                # a figure of the same table is named too: it is the answer
            return figure_question(request, m, got, d)
        if got["kind"] != "ready":
            return dict(got, request=request)
        if got["measure"]["years"]["held"] is False:
            no_years.append(got["measure"])
            continue
        plan["measures"].append(got["measure"])
        gone_too = got["measure"].get("retired")       # in a trend: read in the years IPEDS collected it, and say so
        if gone_too:
            plan["statements"].append(say(d, "retired" + gone_too["one"], what=got["measure"]["name"],
                                          **{k: v for k, v in gone_too.items() if k != "one"}))
        for said in got["measure"].get("row_statements", []):
            if said not in plan["statements"]:
                plan["statements"].append(said)
    if not plan["measures"] and no_years:               # none of the years asked for is held
        names = label_of(request, d, [m["name"] for m in no_years])
        held = "; ".join(dict.fromkeys(m["period"] for m in no_years))
        return decline(d, "years", request, wanted=request["year"]["stated"], what=names, held=held,
                       asked=request["year"]["stated"],
                       closest=dict(text=f"{names} for {held}", request=without(request, year=dict(stated=None, kind="latest"))))
    if not plan["measures"] and gone and not not_set_up and not request["year"].get("stated") and             not by_year(request["year"]) and len(gone) == 1:   # no year asked: the latest year held (owner order
        last = d.one("SELECT MAX(year) FROM measure_years WHERE measure = ? AND n_values > 0", gone[0]["id"])[0]   # 2026-12-05)
        pattern = d.one('SELECT COALESCE(m.period, y.period) FROM dict_measures m JOIN dict_year_meaning y ON y."table" = '
                        "m.\"table\" WHERE m.\"table\" || '.' || m.variable = ?", gone[0]["id"])
        period = fill_years(pattern[0] if pattern else "{Y}", last)
        start = min(trend.calendar_years(period) or {last})
        got = resolve_request(without(request, year=dict(request["year"], span="one year", start=start, end=None, last=None,
                                                         change=False, kind=None, stated=period)), d, short)
        if got["kind"] == "ready":
            got["plan"]["statements"].insert(0, say(d, "latest year held", what=gone[0]["name"], period=period))
            return got
    if not plan["measures"] and gone and not not_set_up:
        first = gone[0]
        return decline(d, "retired" + first["one"], request, wanted=first["id"], what=first["name"], first=first["first"],
                       last=first["last"], after=first["after"])
    for got in gone:                                    # answer the rest, and say what is left out
        plan["statements"].append(say(d, "retired partly" + got["one"], what=got["name"], first=got["first"],
                                      last=got["last"], after=got["after"]))
    if not plan["measures"] and not_set_up:
        first = not_set_up[0]
        near = first.get("closest")
        closest = dict(text=near["text"], request=without(request, measures=[dict(id=near["measure"], row=[])])) if near else None
        return decline(d, "not set up", request, wanted=first["id"], what=first["name"], closest=closest)
    for got in not_set_up:                              # answer the rest, and say what is left out
        plan["statements"].append(say(d, "not set up partly", what=got["name"]))
    if no_years:
        plan["statements"].append(say(d, "years", what=label_of(request, d, [m["name"] for m in no_years]),
                                      held="; ".join(dict.fromkeys(m["period"] for m in no_years)), asked=request["year"]["stated"]))
    partly = [m for m in plan["measures"] if m["years"]["missing"]]
    if partly:
        missing = sorted({y for m in partly for y in m["years"]["missing"]})
        plan["statements"].append(say(d, "years partly", what=label_of(request, d, [m["name"] for m in partly]),
                                      held="; ".join(dict.fromkeys(m["period"] for m in partly)),
                                      missing=", ".join(missing), verb="is" if len(missing) == 1 else "are"))
    pair_measures(plan, d, request["year"])
    for c in request["conditions"]:
        got = measure({"id": c["measure"], "row": []}, d, None)
        if got["kind"] != "ready":
            return dict(got, request=request)
        condition, row = paired(got["measure"], d, request["year"])   # one measure per kind of school, as for figures
        if row is not None:
            pair_statements(plan, d, condition)
        for part in condition.get("parts") or [condition]:          # each measure's own statements (the pension note)
            for said in part.get("row_statements", []):
                if said not in plan["statements"]:
                    plan["statements"].append(said)
        same = [x for x in plan["conditions"] if x["measure"]["id"] == condition["id"] and x["comparison"] == c["comparison"]
                and x["value"] == c["value"]]
        if not same:                                    # one condition per form, paired into one, is one condition
            plan["conditions"].append(dict(measure=condition, comparison=c["comparison"], value=c["value"],
                                           label=code_label(d, condition, c["value"])))
    covered = plan["members"] if plan["members"] is not None else {s["id"] for s in plan["schools"]}
    for m in plan["measures"] + [c["measure"] for c in plan["conditions"]]:
        m["period"] = cohort_period(m, covered, d) or m["period"]
    as_written = {k: copy.deepcopy(request[k]) for k in ("operation", "groups", "schools")}
    system_parent(request, plan, d)                    # a system that reports through one record (bug f29, f30)
    stop = schools_shown(request, plan, d)             # each school, the total, or the mean per school (Part A)
    if stop:
        return stop
    op = request["operation"]                          # a chosen reading may have changed it (split by level)
    if not plan["measures"] and op not in ("count_schools", "list"):
        return decline(d, "no measure", request)
    if op == "schools" and not plan["schools"]:
        return decline(d, "no school", request)
    if op == "school_vs_group" and (not plan["schools"] or plan["members"] is None):
        return decline(d, "needs a comparison group", request)

    if request["breakdown"]:
        stop = breakdown(request, plan, d)
        if stop:
            return stop
        if op in ("schools", "group"):                  # a breakdown is never dropped without a word (owner order
            op = request["operation"] = plan["operation"] = "breakdown"   # 2026-12-05): the schools or the group,
        elif op != "breakdown":                         # broken down; an operation with one figure per school says so
            plan["statements"].append(say(d, "breakdown not applied", set=request["breakdown"]["set"].lower()))
            plan["breakdown"] = None
    elif op == "breakdown":
        return decline(d, "no breakdown", request)
    if op in ("group", "split", "school_vs_group") or (op == "breakdown" and plan["members"] is not None):
        stop = group_method(plan, d)
        if stop:
            return stop
        if plan.get("combine") == "average":            # the mean per school for counts and dollars; rates stay pooled
            for m in plan["measures"]:
                if m.get("method") == "sum":
                    m["method"] = "mean"
            methods = {m.get("method") for m in plan["measures"]}
            if "mean" in methods:
                plan["statements"].append(say(d, "group mean"))
            if "rate" in methods:
                plan["statements"].append(say(d, "group mean rates"))
    elif op in ("schools", "rank", "list") and any(m.get("form") for m in plan["measures"]) and \
            (op != "schools" or len(plan["schools"]) > 1):   # schools compared on finance lines: the forms differ
        said = d.setting("different reporting forms")[1]
        if said not in plan["statements"]:
            plan["statements"].append(said)
    if op == "split":
        reading = request["split_by"] or d.one("SELECT reading FROM dict_terms WHERE term='split by' AND is_default='yes'")[0]
        column, statement = d.setting("split by", reading)
        plan["split"] = column.partition(".")[2]
        plan["statements"].append(statement)
    if op == "rank":
        rank_plan(request, plan, d)
    if op == "school_vs_group" and plan["measures"][0]["rates"]:
        threshold = int(re.findall(r"\d+", d.setting("ranking guard")[0])[0])
        plan["small_cohort"] = dict(threshold=threshold, text=d.setting("small cohort")[1])
    plan["campus_notes"] = dict(d.q("SELECT condition, statement FROM dict_terms WHERE term='related campus'"))
    if by_year(request["year"]):                        # years chosen release by release: a trend, or one named year
        stop = trend.plan(request, plan, d, lambda key, **f: say(d, key, **f))
        if stop:
            return stop
    outside = d.one("SELECT what_to_say, pointer FROM dict_outside_ipeds WHERE topic=?", request["topic"]) \
        if request.get("topic") else None
    if plan.get("shown_changed"):                       # the conversation keeps the request as the model wrote it,
        request = dict(request, **as_written)           # so the next turn can copy it (change A)
    if outside:                                         # a part of the question IPEDS lacks, named beside the answer
        plan["statements"].append(say(d, "not collected partly", say=outside[0]) +
                                  (" " + say(d, "not collected source", pointer=outside[1]) if outside[1] else ""))
    return outcome("ready", plan=plan, request=request)


def other_campuses(name, unitid, d):
    """The campuses offered beside a main campus: schools whose name begins with the main campus's own name before
    its campus part ("Rutgers University" for Rutgers University-New Brunswick), else the school search's names."""
    base = d.name(unitid).split("-")[0].strip()
    same = [dict(id=u, name=n) for u, n in d.q("SELECT UNITID, INSTNM FROM directory WHERE year = ? AND INSTNM LIKE ? AND UNITID <> ? "
                                                "ORDER BY INSTNM", d.year, base + "%", unitid)]
    return same or [c for c in picker_names(name, d) if c["id"] != unitid]


def main_campus(request, d):
    """A school written as a name that several campuses share ("Ohio State", "Rutgers"): its main campus, from
    school_nicknames.csv kind `main campus` (owner decision 2026-12-02, 9.11). Returns the request, with the main
    campus filled in where the model left the school open, and the (name, unitid) pairs read that way."""
    main = {tuple(sl.words(n)): int(u) for n, u in d.q("SELECT nickname, unitid FROM dict_school_nicknames WHERE kind = 'main campus'")}
    read, out = [], request
    for i, s in enumerate(request["schools"]):
        u = main.get(tuple(sl.words(s["name"] or "")))
        if u and s["id"] in (None, u):
            if s["id"] is None:
                out = copy.deepcopy(out) if out is request else out
                out["schools"][i]["id"] = u
            read.append((s["name"], u))
    return out, read


def years_shown(request):
    """Part A (owner decision 2026-12-02): `years_shown` decides whether a period is shown year by year, summed,
    averaged, or as the change between its first and last year (the difference and the percent change)."""
    shown, year = request.get("years_shown"), request["year"]
    if shown == "change" and is_trend(year):
        year["change"] = True
    elif shown in ("each", "sum", "average"):
        year["change"] = False


def system_parent(request, plan, d):
    """A group whose every school is one parent record or reports through it (FLAGS, the measure's own parent/child
    columns) is answered for that record, named, instead of as a group sum that leaves out the parent (an administrative
    office is outside the national universe) or counts each campus as missing (bug f29, f30, 2026-12-02)."""
    if request["operation"] != "group" or len(request["groups"]) != 1 or plan["schools"] or not plan["measures"]:
        return
    flags = {tuple(m["parent_child"]) if m.get("parent_child") else None for m in plan["measures"]}
    if len(flags) != 1 or None in flags:
        return
    flag, parent_column = next(iter(flags))
    members = {u for (u,) in d.q("SELECT unitid FROM group_membership WHERE group_name = ? AND year = ?", request["groups"][0], d.year)}
    if len(members) < 2:
        return
    rows = d.q(f'SELECT UNITID, "{flag}", "{parent_column}" FROM FLAGS WHERE year = ? AND UNITID IN ({",".join("?" * len(members))})',
               d.year, *members)
    parents = {p for _, f, p in rows if f in (1, 2, 3, 6)}
    if len(rows) != len(members) or len(parents) != 1 or any(f not in (1, 2, 3, 6) for _, f, _ in rows):
        return
    parent = parents.pop()
    group = request["groups"][0]
    request["groups"], request["schools"] = [], [dict(name=d.name(parent), id=parent)]
    request["operation"] = plan["operation"] = "schools"
    plan["shown_changed"] = True
    plan["schools"], plan["members"], plan["scope"] = [dict(id=parent, name=d.name(parent))], None, None
    plan["statements"].append(say(d, "system parent", group=group, school=d.name(parent)))


def setting_number(d, term):
    found = re.findall(r"\d+", d.setting(term)[0] or "")
    return int(found[0]) if found else 0


def schools_shown(request, plan, d):
    """Part A (owner decision 2026-12-02): each school, the total, or the mean per school (rates stay pooled from
    summed counts). With nothing said, a small group over several years is shown school by school (convention 3,
    terms.csv `schools shown each by default`). Returns a decline, or None; changes the operation where needed."""
    shown, op, year = request.get("schools_shown"), request["operation"], request["year"]
    several = is_trend(year) and request.get("years_shown") != "one" and not year.get("change")
    group = plan["members"] is not None and plan.get("peer_members") is None
    name = plan["scope"] or " and ".join(request["groups"]) or "the group"
    if not shown and several and group and op in ("group", "rank", "list") and             0 < len(plan["members"]) <= setting_number(d, "schools shown each by default"):
        shown = "each"
        plan["statements"].append(d.setting("schools shown each by default")[1])
    if shown == "each" and group and op in ("group", "rank", "list", "schools") and (several or op in ("group", "schools")):
        limit = setting_number(d, "schools shown at most")
        members = plan["members"] | {s["id"] for s in plan["schools"]}
        if len(members) > limit:                        # more than a chart can show (owner decision 2026-12-02)
            if not several:
                request["operation"] = plan["operation"] = "rank"   # one year, a big group: the ranking shows each
                plan["shown_changed"] = True
                return None
            plan["no_chart"] = True                     # the school-by-year table, no chart, the total offered
            plan["statements"].append(say(d, "too many schools", group=name, n=len(members), limit=limit))
            plan.setdefault("offers", []).append(dict(label=say(d, "total offer", group=name),
                                                      request=without(request, schools_shown="total")))
        named = {s["id"] for s in plan["schools"]}
        plan["schools"] += sorted((dict(id=u, name=d.name(u)) for u in members - named), key=lambda s: s["name"] or "")
        request["operation"] = plan["operation"] = "schools"
        plan["shown_changed"] = True
        plan["statements"].append(say(d, "each school of group", group=name, n=len(members), year=trend.label(d.year)))
    elif shown in ("total", "average") and op in ("schools", "rank", "list") and (group or len(plan["schools"]) > 1):
        if not group:                                   # the named schools taken together
            plan["members"] = {s["id"] for s in plan["schools"]}
            names = " and ".join(s["name"] for s in plan["schools"])
            plan["scope"] = say(d, "named schools label", n=len(plan["schools"]))
            plan["statements"].append(say(d, "named schools total", schools=names,
                                          how="the mean per school" if shown == "average" else "their total"))
        plan["schools"] = []
        request["operation"] = plan["operation"] = "group"
        plan["shown_changed"] = True
    if shown == "average" and request["operation"] in ("group", "split"):
        plan["combine"] = "average"                     # the methods and their statements follow group_method
    return None


SCHOOL_OPTIONS = 3


def picker_names(name, d):
    """The nearest schools for a name: the names an ambiguous abbreviation stands for (school_nicknames.csv kind
    'ambiguous'), or the schools whose names best match what the user wrote, misspellings allowed."""
    row = next((p for n, p in d.q("SELECT nickname, search_phrase FROM dict_school_nicknames WHERE kind = 'ambiguous'")
                if sl.words(n) == sl.words(name)), None)
    nick = next(((u, p) for n, u, p in d.q("SELECT nickname, unitid, search_phrase FROM dict_school_nicknames "
                                         "WHERE kind IN ('direct', 'alias', 'picker')") if sl.words(n) == sl.words(name)), None)
    if nick and not row:                                # a nickname: its school first, or its search phrase
        first = [c for c in sl.search_schools(d.name(int(nick[0])), d.db_path, 1)] if nick[0] else []
        rest = sl.search_schools(nick[1] or name, d.db_path) if nick[1] else []
        return first + [c for c in rest if c["id"] not in {f["id"] for f in first}]
    if row:
        found = []
        for phrase in (p.strip() for p in row.split(";") if p.strip()):
            found += [c for c in sl.search_schools(phrase, d.db_path, 1) if c["id"] not in {f["id"] for f in found}]
        return found
    vocabulary = sl.get_index(d.db_path)["vocabulary"]
    return sl.search_schools(sl.corrected(name, vocabulary), d.db_path)


def shared_abbreviations(request, d):
    """A school written as an abbreviation several schools share ("bu", "u of m") goes to the picker, whichever school
    the model chose for it."""
    shared = {tuple(sl.words(n)) for (n,) in d.q("SELECT nickname FROM dict_school_nicknames WHERE kind = 'ambiguous'")}
    if not any(s["id"] is not None and tuple(sl.words(s["name"])) in shared for s in request["schools"]):
        return request
    request = copy.deepcopy(request)
    for s in request["schools"]:
        if tuple(sl.words(s["name"])) in shared:
            s["id"] = None
    return request


def system_or_school(request, d, short):
    """A name that means a system or one of its schools ("unc"): when the request uses one and not the other, ask,
    with both as options (school_nicknames.csv kind 'system or school', found by the shortlist)."""
    for e in (short or {}).get("either") or []:
        has_school = any(s["id"] == e["school"] for s in request["schools"])
        has_group = e["group"] in request["groups"]
        if has_school == has_group:
            continue
        as_group, as_school = copy.deepcopy(request), copy.deepcopy(request)
        as_group["schools"] = [s for s in as_group["schools"] if s["id"] != e["school"]]
        as_group["groups"] = list(dict.fromkeys(as_group["groups"] + [e["group"]]))
        if as_group["operation"] == "schools" and not as_group["schools"]:
            as_group["operation"] = "group"
        as_school["groups"] = [g for g in as_school["groups"] if g != e["group"]]
        if not any(s["id"] == e["school"] for s in as_school["schools"]):
            as_school["schools"].append(dict(name=e["name"], id=e["school"]))
        if as_school["operation"] in ("group", "split"):
            as_school["operation"] = "schools"
        statement = (d.one("SELECT statement FROM group_list WHERE group_name = ?", e["group"]) or (e["group"],))[0]
        return outcome("clarify", question=(d.setting("system or school")[1] or "").format(name=e["name"]),
                       options=[dict(label=statement or e["group"], request=as_group), dict(label=d.name(e["school"]), request=as_school)])
    return None


def state_or_school(request, d):
    """A name that is both a state and a school ("Michigan"): ask which, as the "state or school" setting says.
    Asked for a new question whose only group is a state, with no school named, when a school is called by the
    state's name: the setting's condition lists those name patterns ("University of {state}"). Not asked when the
    question counts or lists schools, which only a group can answer."""
    if request["schools"] or len(request["groups"]) != 1 or \
            request["operation"] in ("count_schools", "list", "define", "data_exists"):
        return None
    group = request["groups"][0]
    row = d.one("SELECT parent, statement FROM group_list WHERE group_name=?", group)
    condition, question = d.setting("state or school")
    if not row or row[0] != "State" or not question:
        return None
    state = group.partition(": ")[2]
    found = []
    for pattern in (p.strip() for p in (condition or "").split(";") if p.strip()):
        name = pattern.format(state=state)
        for u, n in d.q("SELECT UNITID, INSTNM FROM directory WHERE year = ? AND (INSTNM = ? OR INSTNM LIKE ?) ORDER BY INSTNM",
                        d.year, name, name + "-%"):
            if u not in {f["id"] for f in found}:
                found.append(dict(id=u, name=n))
    found = found[:SCHOOL_OPTIONS]
    if not found:
        return None
    options = [dict(label=row[1] or group, request=request)]
    for s in found:
        r = copy.deepcopy(request)
        r["groups"], r["schools"] = [], [dict(name=s["name"], id=s["id"])]
        if r["operation"] in ("group", "split"):
            r["operation"] = "schools"
        options.append(dict(label=s["name"], request=r))
    return outcome("clarify", question=question.format(state=state), options=options)


def paired(m, d, year):
    """The measure, or (when a term reading names one measure per kind of school, terms.csv applies_to) one measure
    made of those parts, each school taking the part that applies to it. Returns (measure, the reading or None)."""
    row = d.one("SELECT term, reading FROM dict_terms WHERE measure=? AND COALESCE(applies_to, '') <> '' "
                "AND status='in use' ORDER BY rowid", m["id"])
    if not row:
        return m, None
    parts = []
    for mid, applies, shown in d.q("SELECT measure, applies_to, shown_as FROM dict_terms WHERE term=? AND reading=? "
                                   "AND COALESCE(applies_to, '') <> '' AND status='in use' ORDER BY rowid", *row):
        got = dict(kind="ready", measure=m) if mid == m["id"] else measure({"id": mid, "row": []}, d, year)
        if got["kind"] == "ready":
            parts.append(dict(got["measure"], applies_to=applies, members=d.members(applies), shown_as=shown))
    if len(parts) < 2:
        return m, None
    return dict(parts[0], name=parts[0]["shown_as"] or parts[0]["name"], parts=parts,
                rates=[r for p in parts for r in p["rates"]]), row


def pair_statements(plan, d, m):
    """The statements for a measure made of parts: the kinds of school it covers, and, when the parts are lines of
    different finance forms, the reporting-forms statement (the measures are not strictly comparable)."""
    covered = plan["members"] if plan["members"] is not None else {s["id"] for s in plan["schools"]}
    kinds = [p["applies_to"] for p in m["parts"] if p["members"] & covered]
    said = [d.setting("kind of school", "Measure by kind of school")[1]] if len(kinds) > 1 else []
    said = [s.format(kinds=", ".join(p["applies_to"] for p in m["parts"])) for s in said if s]
    if len({p.get("form") for p in m["parts"] if p.get("form")}) > 1:
        said.append(d.setting("different reporting forms")[1])
    for s in said:
        if s not in plan["statements"]:
            plan["statements"].append(s)


def pair_measures(plan, d, year):
    """Each measure that a term reading pairs by kind of school becomes one measure of parts (see paired); a group
    with more than one kind is shown separately for each."""
    out, done = [], set()
    for m in plan["measures"]:
        new, row = paired(m, d, year)
        if row is None:
            out.append(m)
            continue
        if row in done:
            continue
        done.add(row)
        out.append(new)
        pair_statements(plan, d, new)
    plan["measures"] = out


def cohort_rule(m, covered, d):
    """The entering-cohort rule for a measure, as (kind, offset from the release year): the measure's own, otherwise its
    table's, for the first school level the schools cover (year_meaning.csv entering_cohort). None if it has none."""
    own = d.one("SELECT entering_cohort FROM dict_measures WHERE \"table\" || '.' || variable = ?", m["id"])
    table_rule = d.one('SELECT entering_cohort FROM dict_year_meaning WHERE "table"=?', m.get("period_table"))
    rule = (own and own[0]) or (table_rule and table_rule[0])
    if not rule:
        return None
    parts = [p.strip().partition(" for ") for p in rule.split(";")]
    pick = next((t for t, _, g in parts if not g or covered & d.members(g)), parts[0][0])
    kind, offset = pick.rsplit(" ", 1)
    return kind, int(offset)


def cohort_period(m, covered, d, year=None):
    """'students who entered in fall 2018, status as of August 31, 2024', from offsets to the release year.

    The measure's own entering_cohort wins; otherwise the table's, which may differ by school level.
    Where the schools asked about span levels, each cohort is named with its level. `year`: the release year (default
    the latest), for a trend."""
    year_ = year or d.year
    own = d.one('SELECT entering_cohort FROM dict_measures WHERE "table" || \'.\' || variable = ?', m["id"])
    table_rule = d.one('SELECT entering_cohort, period FROM dict_year_meaning WHERE "table"=?', m["period_table"])
    rule = (own and own[0]) or (table_rule and table_rule[0])
    if not rule:
        return None
    cohorts = []
    for part in rule.split(";"):
        text, _, group = part.strip().partition(" for ")
        kind, offset = text.rsplit(" ", 1)
        entered = year_ + int(offset)
        label = f"fall {entered}" if kind == "fall" else f"{entered}-{str(entered + 1)[2:]}"
        if not group or covered & d.members(group):
            cohorts.append((label, group))
    if not cohorts:
        return None
    named = cohorts[0][0] if len(cohorts) == 1 or len({c for c, _ in cohorts}) == 1 else \
        " or ".join(f"{c} ({g.lower()} schools)" for c, g in dict.fromkeys(cohorts))
    status = fill_years(table_rule[1], year_)
    status = status[0].lower() + status[1:] if status else ""
    status = status.replace("status of student as of", "status as of")
    return d.setting("cohort period")[1].format(cohort=named, status=status)


def supports(d, measure_id, set_name):
    table, _, column = measure_id.partition(".")
    return d.one("SELECT 1 FROM breakdown_sets WHERE set_name=? AND \"table\"=? AND status IN ('loaded', 'additive') AND "
                 "((stored_as='rows' AND measure=?) OR (stored_as='columns' AND total=?))", set_name, table, column, column)


def switch_to_detail(request, d, plan):
    """A breakdown asked for on a summary measure with no breakdown of its own uses the measure's detailed equivalent
    (measures.csv, detailed_measure), and says so."""
    for m in request["measures"]:
        if supports(d, m["id"], request["breakdown"]["set"]):
            continue
        link = d.one("SELECT detailed, rows FROM detail_links WHERE measure=? AND status='loaded'", m["id"])
        if not link:
            continue
        detailed, rows = link[0], json.loads(link[1])
        if detailed.startswith("rate:"):                # a percent whose detailed equivalent is a rate: the set's own
            name = d.one("SELECT shown_name FROM dict_measures WHERE \"table\" || '.' || variable = ?", m["id"])   # codes
            plan["statements"].append(d.setting("detailed measure")[1].format(          # choose the cohort (owner
                summary=(name or (m["id"],))[0] or m["id"], detailed=detailed[5:]))   # order 2026-12-05)
            m["id"], m["row"] = detailed, []
            continue
        table = detailed.partition(".")[0]
        labels = [label for k, v in rows.items() for (label,) in
                  d.q('SELECT label FROM dict_category_codes WHERE in_latest = \'yes\' AND "table"=? AND UPPER("column")=UPPER(?) AND code=? AND '
                      '"default" IS NULL', table, k, str(v))]
        names = dict(d.q('SELECT "table" || \'.\' || variable, shown_name FROM dict_measures '
                         'WHERE "table" || \'.\' || variable IN (?, ?)', m["id"], detailed))
        plan["statements"].append(d.setting("detailed measure")[1].format(
            summary=names.get(m["id"], m["id"]), detailed=", ".join([names.get(detailed, detailed)] + labels)))
        for unitid, summary, value in d.q("SELECT unitid, summary, detailed FROM detail_link_exceptions WHERE measure=?", m["id"]):
            if unitid in {s["id"] for s in request["schools"]}:
                plan["caveats"].append(d.setting("detail differs")[1].format(
                    school=d.name(unitid), summary=f"{summary:,.0f}", detailed="no row" if value is None else f"{value:,.0f}"))
        m["id"], m["row"] = detailed, as_row(first_present(rows_of(m), rows))


def topic_plan(plan, request, d, short=None):
    """define and data_exists: which of the three answers applies is decided by the dictionary."""
    found = []
    for m in request["measures"]:
        row = d.one('SELECT m."table", m.variable, m.shown_name, m.long_description, m.in_first_version, '
                    'm.unit, COALESCE(m.period, y.period), y.caveat FROM dict_measures m JOIN dict_year_meaning y '
                    'ON y."table" = m."table" WHERE m."table" || \'.\' || m.variable = ?', m["id"])
        if row:
            found.append(dict(zip(("table", "variable", "name", "definition", "set_up", "unit", "period", "caveat"), row)))
            found[-1]["period"] = fill_years(found[-1]["period"], d.year)
            found[-1]["breaks"] = [note for tables, note in d.q("SELECT tables, note_shown FROM dict_comparability_breaks "
                                                                "WHERE status = 'approved' AND rows IS NULL")   # a break on
                                   if row[0] in [t.strip() for t in (tables or "").split(",")]]   # some rows only: trends
            gone = retired(d, m["id"])
            if gone:                                    # data that existed is never "not found"
                found[-1]["retired"] = say(d, "retired" + gone["one"], what=found[-1]["name"], **gone)
            found[-1]["years_held"] = years_held(d, m["id"], row[6])
    outside = d.one("SELECT topic, what_to_say, pointer FROM dict_outside_ipeds WHERE topic=?", request["topic"] or "")
    plan["topic"] = dict(asked=request["topic"], measures=found,
                         outside=dict(zip(("topic", "say", "pointer"), outside)) if outside else None)
    if request["operation"] == "define":
        plan["topic"]["explained"] = explanations(request, d)
        if plan["topic"]["explained"] or found:
            return outcome("ready", plan=plan, request=request)
        if request.get("general") and not outside and not any(c.isdigit() for c in request["general"]):
            plan["topic"]["explained"] = [say(d, "explanation general", text=request["general"])]
            plan["general_explanation"] = True          # logged: a word the dictionary does not explain yet
            return outcome("ready", plan=plan, request=request)
    if not found and not outside:                       # nothing matched: "not found", never "IPEDS does not collect"
        matches = closest_matches(short)
        plan["topic"]["not_found"] = say(d, "not found topic", topic=request["topic"] or "that") + \
            (" " + say(d, "closest matches", matches=matches) if matches else "")
        plan["search_miss"] = True
    elif outside:
        plan["topic"]["say"] = say(d, "not collected", say=outside[1]) + \
            (" " + say(d, "not collected source", pointer=outside[2]) if outside[2] else "")
    ready = [m for m in request["measures"] if any(f["set_up"] == "yes" and f"{f['table']}.{f['variable']}" == m["id"]
                                                    for f in found)]
    if request["operation"] == "data_exists" and ready and (request["schools"] or request["groups"]):
        figures = without(request, operation="schools" if request["schools"] and not request["groups"] else "rank",
                          measures=ready, topic=None)  # the figures asked for beside the years: offered, not shown unasked
        who = ", ".join([s["name"] for s in request["schools"]] + request["groups"])
        plan.setdefault("offers", []).append(dict(label=say(d, "years held offer", what=found[0]["name"], who=who), request=figures))
    return outcome("ready", plan=plan, request=request)


def years_held(d, mid, pattern):
    """The years a measure is held, from the releases that hold it (measure_years): first to last, how many releases,
    any release in between without it, and the years only earlier-year columns hold, labelled with their release."""
    own = (d.one("SELECT own_column FROM dict_measures WHERE UPPER(\"table\" || '.' || variable) = UPPER(?)", mid) or ("",))[0]
    if own and own.upper() != mid.upper():              # an earlier-year column: the years of its figure
        mid = own
        pattern = d.one("SELECT period FROM dict_measures WHERE UPPER(\"table\" || '.' || variable) = UPPER(?)", own)[0]
    held = [y for (y,) in d.q("SELECT year FROM measure_years WHERE UPPER(measure) = UPPER(?) AND n_values > 0 ORDER BY year",
                              mid)]
    if not held:
        return ""
    rule = (d.one("SELECT COALESCE(m.entering_cohort, y.entering_cohort) FROM dict_measures m JOIN dict_year_meaning y "
                  "ON y.\"table\" = m.\"table\" WHERE UPPER(m.\"table\" || '.' || m.variable) = UPPER(?)", mid) or ("",))[0]
    if rule:                                            # a cohort measure: the entering cohorts, as in a trend
        kind, offset = rule.split(";")[0].partition(" for ")[0].strip().rsplit(" ", 1)
        when = lambda y: f"{kind} {y + int(offset)}"
    else:
        when = lambda y: fill_years(pattern, y) or f"{y}-{(y + 1) % 100:02d}"
    key = ("years held cohorts" if rule else "years held") if len(held) > 1 else "years held one"
    text = say(d, key, first=when(held[0]), last=when(held[-1]), n=len(held))
    gaps = [y for y in range(held[0], held[-1]) if y not in held]
    if gaps:
        text += "; " + say(d, "years held gap", years=", ".join(when(y) for y in gaps))
    backs = sorted(int(b) for (b,) in d.q("SELECT years_back FROM dict_measures WHERE UPPER(own_column) = UPPER(?) "
                                          "AND years_back <> '0'", mid))
    if backs:                                           # owner decision 2026-11-25: shown with the release they came from
        text += "; " + say(d, "years held earlier", years=", ".join(when(held[0] - k) for k in reversed(backs)),
                           release=f"{held[0]}-{(held[0] + 1) % 100:02d}")
    return text


def explanations(request, d):
    """define: the texts that explain a word, in the order of sources (owner, Part 5f): the reviewed concepts table,
    then the official glossary (labelled with its edition, followed by the app's own convention for the same word in
    terms.csv). Measures come after these, from their own descriptions."""
    out = []
    for x in sorted(request.get("explain") or [], key=lambda x: x["kind"] != "concepts"):
        if x["kind"] == "concepts":
            row = d.one("SELECT explanation, source, app_convention FROM dict_concepts WHERE concept=?", x["key"])
            if row:
                out.append(say(d, "explanation concept", name=x["key"], text=row[0], source=row[1]) +
                           (" " + say(d, "explanation convention", text=row[2]) if row[2] else ""))
        else:
            row = d.one("SELECT definition, edition FROM dict_glossary WHERE term=? AND historical IS NULL", x["key"])
            if row:
                plain = " ".join(re.sub(r"\(.*?\)", "", x["key"]).lower().split())   # "Net price (NP)" -> "net price"
                own = d.one("SELECT statement FROM dict_terms WHERE term=? AND statement IS NOT NULL AND status='in use'", plain)
                out.append(say(d, "explanation glossary", name=x["key"], text=row[0], edition=row[1]) +
                           (" " + say(d, "explanation convention", text=own[0]) if own else ""))
    return out


def code_label(d, m, value):
    """A coded measure's condition value as IPEDS labels it in the release's year (step 5.2), or None."""
    if m.get("unit") != "coded" or not m.get("column"):
        return None
    row = d.one('SELECT label FROM value_labels WHERE local_table=? AND "column"=? AND code=? ORDER BY year = ? DESC, '
                "year DESC", m["table"], m["column"].upper(), str(value).strip(), d.year)
    return row[0] if row else None


def own_columns(request, d):
    """Owner decision 2026-11-25: a figure held for several years in one table is read from each release's own column.
    An earlier-year column in the request becomes its own column (measures.csv `own_column`). With no year of its own,
    the request asks for the year that column holds, from the release that published it; several earlier years of one
    figure named together become a trend over those years. Changes the request in place."""
    rows = [d.one('SELECT own_column, years_back, period FROM dict_measures WHERE UPPER("table" || \'.\' || variable) '
                  "= UPPER(?)", m["id"]) for m in request["measures"]]
    if not any(r and r[0] and r[1] != "0" for r in rows):
        return
    named = []                                          # the years asked for: every member named, the own column too
    for m, row in zip(request["measures"], rows):
        if row and row[0]:
            named.append(int(re.search(r"(?:19|20)\d\d", fill_years(row[2], d.year)).group()))
            m["id"] = row[0]
    seen, kept = set(), []
    for m in request["measures"]:                      # the same own column named twice is one measure
        key = (m["id"].upper(), json.dumps(m["row"], sort_keys=True))
        if key not in seen:
            seen.add(key)
            kept.append(m)
    request["measures"] = kept
    if by_year(request["year"]):
        return                                          # the user's own years: kept
    first, last = min(named), max(named)
    span = "one year" if first == last else "a range of years"
    request["year"] = dict(request["year"], span=span, start=first, end=last + 1 if span == "one year" else last,
                           last=None, change=False, kind=None)


# ---------------------------------------------------------------- terms
def term_readings(d, term):
    return d.q("SELECT reading, kind, measure, condition, is_default, default_for, always_ask, statement, shown_as "
               "FROM dict_terms WHERE term=? AND status='in use' ORDER BY rowid", term)


def with_reading(request, d, term, reading):
    """A copy of the request with one term reading applied."""
    r = copy.deepcopy(request)
    rows = [x for x in term_readings(d, term) if x[0] == reading]
    measures = [dict(id=x[2], row=row_from(x[3])) for x in rows if x[1] == "measure" and x[2]]
    if measures:
        r["measures"] = measures
    for x in rows:
        if x[1] == "group" and x[2] and (x[3] or "")[:1] in "<>":     # a cut-off, such as admission rate < 25
            comparison, value = x[3].split()
            r["conditions"].append(dict(measure=x[2], comparison=comparison, value=value))
    r["readings"] = [y for y in r["readings"] if y["term"] != term] + [dict(term=term, reading=reading)]
    return r


def row_from(condition):
    """'EAPCAT = 21000' -> [{"column": "EAPCAT", "code": "21000"}]."""
    if condition and "=" in condition and condition[:1] not in "<>":
        column, _, code = condition.partition("=")
        return [dict(column=column.strip(), code=code.strip())]
    return []


def fill_reading(request, d, term, reading):
    """Apply a chosen reading under the precedence rule: a measure the user stated wins over the reading's, and the
    reading only fills rows and measures that are still empty."""
    rows = term_readings(d, term)
    picked = [x for x in rows if x[0] == reading]
    offered = {x[2]: row_from(x[3]) for x in picked if x[1] == "measure" and x[2]}
    in_term = {x[2] for x in rows if x[2]}
    in_term |= {detailed for mid in list(in_term) for (detailed,) in   # a stated measure that is the detailed form of
                d.q("SELECT detailed FROM detail_links WHERE measure=? AND status='loaded'", mid)}   # the term's own is
    stated = {m["id"]: m for m in request["measures"]}  # that measure stated: the reading adds no copy of it (2026-12-09)
    if offered and stated.keys() & offered.keys():      # the reading covers a stated measure: merge, stated rows first
        merged = [dict(id=mid, row=as_row(first_present(rows_of(stated.get(mid, {})), rows_of({"row": extra}))))
                  for mid, extra in offered.items()]
        request["measures"] = merged + [m for m in request["measures"] if m["id"] not in offered]
    elif offered and not stated.keys() & in_term:       # no measure of this term stated yet: the reading fills it
        request["measures"] += [dict(id=mid, row=extra) for mid, extra in offered.items()]
    for x in picked:                                    # a cut-off, such as admission rate < 25, adds a condition
        if x[1] == "group" and x[2] and (x[3] or "")[:1] in "<>":
            comparison, value = x[3].split()
            condition = dict(measure=x[2], comparison=comparison, value=value)
            if condition not in request["conditions"]:
                request["conditions"].append(condition)



# ---- Fields of study and majors (owner order 2026-12-08)
def cip_codes(d, code):
    """The CIP codes a field of study names: a subject's codes (subjects.csv), or the code itself."""
    row = d.one("SELECT sum_of FROM dict_category_codes WHERE \"column\" = 'CIPCODE' AND code = ? AND level = 'subject'", code)
    return sorted(x.strip() for x in row[0].split(",")) if row else [str(code)]


def code_named(d, table, column, name):
    """The code a category name means in a table's column: its label, a synonym or the code itself. Where a subject
    and a single code share the name, the subject wins (owner order 2026-12-09); the code itself names the code."""
    found = [(code, level) for code, label, syn, level in
             d.q('SELECT code, label, synonyms, level FROM dict_category_codes WHERE in_latest = \'yes\' AND "table" = ? '
                 'AND UPPER("column") = UPPER(?)', table, column)
             if name.strip().lower() in {label.lower(), code.lower()} | {s.strip().lower() for s in (syn or "").split(";")}]
    exact = [code for code, _ in found if code.lower() == name.strip().lower()]
    return (exact or [code for code, level in found if level == "subject"] or [code for code, _ in found] or [None])[0]


def one_code_subjects(request, d):
    """A subject made of one code (Economics = 45.06, Psychology = 42) is that code: the shortlist offers the subject
    where both share a name (owner order 2026-12-09), and the code's own rules (series within a family) still apply."""
    def code_of(code):
        row = d.one("SELECT sum_of FROM dict_category_codes WHERE \"column\" = 'CIPCODE' AND code = ? AND level = 'subject'",
                    str(code)) if str(code).startswith("S:") else None
        return row[0].strip() if row and row[0] and "," not in row[0] else code
    if not any(str(p["code"]).startswith("S:") for m in request["measures"] for p in m["row"]):
        return request
    request = copy.deepcopy(request)
    for m in request["measures"]:
        m["row"] = [dict(p, code=code_of(p["code"])) if p["column"].upper() == "CIPCODE" else p for p in m["row"]]
    return request


def parts_as_rows(request, d):
    """A rows breakdown's named parts (owner order 2026-12-09: a breakdown keeps the parts asked for, never all of
    them). A part that is not one of the set's own parts but names a code of its column (a subject or series of
    fields) is read as that row of each measure instead: computer science within degrees by field is computer
    science's own figures. With no part of the set's own left, there is no breakdown."""
    b = request.get("breakdown")
    if not b or not b.get("parts"):
        return request
    row = d.one("SELECT \"table\", \"column\" FROM breakdown_sets WHERE set_name = ? AND stored_as = 'rows' AND "
                "status IN ('loaded', 'additive') LIMIT 1", b["set"])
    if not row:
        return request
    table, column = row
    own = {label.lower() for (label,) in d.q("SELECT label FROM breakdown_parts WHERE set_name = ?", b["set"])}
    moved = [(p, code_named(d, table, column, p)) for p in b["parts"] if p.lower() not in own]
    moved = [(p, code) for p, code in moved if code]
    if len(moved) != 1:                                 # several fields as rows would be one page each: left as asked
        return request
    request = copy.deepcopy(request)
    part, code = moved[0]
    for m in request["measures"]:
        if m["id"].partition(".")[0] != table:          # a summary measure: its detailed equivalent carries the field
            link = d.one("SELECT detailed, rows FROM detail_links WHERE measure=? AND status='loaded'", m["id"])
            if not link or link[0].partition(".")[0] != table:
                return request
            m["id"], m["row"] = link[0], as_row(first_present(rows_of(m), json.loads(link[1])))
        m["row"] = [p for p in m["row"] if p["column"].upper() != column.upper()] + [dict(column=column, code=code)]
    rest = [p for p in b["parts"] if p != part]
    request["breakdown"] = dict(b, parts=rest) if rest else None
    if not rest and request["operation"] == "breakdown":
        request["operation"] = "schools" if request["schools"] else "group"
    return request


def field_rows(request, d):
    """A table that counts only some fields of study marks the row of each field it holds with the field's CIP code
    (category_codes.csv `field`). A field named on such a measure (a CIP row of any table) is read at that row; any
    other field is outside the table: the decline names the fields it holds and offers the same field, schools and
    years from the "field not collected" message row's measure (degrees awarded), which "yes" carries out. Rows of
    another table that no rule uses are dropped, as before. Returns a decline, or None."""
    for m in request["measures"]:
        table = m["id"].partition(".")[0]
        held = d.q('SELECT "column", code, field FROM dict_category_codes WHERE in_latest = \'yes\' AND "table" = ? AND '
                   "field IS NOT NULL ORDER BY rowid", table)
        asked = next((p for p in m["row"] if p["column"].upper() == "CIPCODE"), None) if held else None
        if asked:
            match = [(c, k) for c, k, f in held if [f] == cip_codes(d, asked["code"])]
            if not match:
                instead = d.one("SELECT measure FROM dict_terms WHERE term = 'message' AND reading = 'field not collected'")[0]
                named = lambda mid: (d.one('SELECT shown_name FROM dict_measures WHERE "table" || \'.\' || variable = ?', mid)
                                     or (mid,))[0]
                field = row_label(d, asked.get("table") or instead.partition(".")[0], "CIPCODE", asked["code"])
                fields = ", ".join(row_label(d, instead.partition(".")[0], "CIPCODE", f) for _, _, f in held)
                offer = without(request, measures=[dict(id=instead, row=[dict(column=asked["column"], code=asked["code"])])],
                                breakdown=None, operation="schools" if request["operation"] == "breakdown" else request["operation"])
                return decline(d, "field not collected", request, wanted=m["id"], what=named(m["id"]), fields=fields, field=field,
                               closest=dict(text=f"{named(instead)}, {field}", request=offer))
            m["row"] = [p for p in m["row"] if p is not asked] + [dict(column=match[0][0], code=match[0][1])]
    for m in request["measures"]:
        table = m["id"].partition(".")[0]
        m["row"] = [{k: v for k, v in p.items() if k != "table"} for p in m["row"] if p.get("table") in (None, table)]
    return None


def majors(request, d, plan):
    """The request's `majors` (first, second or both) sets the row of the column its terms.csv reading names, on every
    measure whose table has that column. Both only within one field or subject: a figure that adds up several fields
    (all fields, or parts combined into one) keeps the default and says why; a breakdown by field of study shows each
    field with both, and no total (plan["no_total"])."""
    choice = request.get("majors")
    if not choice:
        return
    column, _, code = (d.setting("majors", choice)[0] or "").partition("=")
    column, code = column.strip(), code.strip()
    first = (d.setting("majors")[0] or "").partition("=")[2].strip()
    for m in request["measures"]:
        table = m["id"].partition(".")[0]
        if not column or not d.one('SELECT 1 FROM dict_category_codes WHERE "table" = ? AND UPPER("column") = UPPER(?)', table, column):
            continue
        use = code
        if choice == "both":
            cip = next((p["code"] for p in m["row"] if p["column"].upper() == "CIPCODE"), None) or \
                (d.one('SELECT default_code FROM row_keys WHERE "table" = ? AND UPPER("column") = \'CIPCODE\'', table) or (None,))[0]
            level = d.one('SELECT level FROM dict_category_codes WHERE in_latest = \'yes\' AND "table" = ? AND '
                          'UPPER("column") = \'CIPCODE\' AND code = ?', table, cip) if cip else None
            b = request.get("breakdown") or {}
            by_field = b.get("set") and (d.one('SELECT UPPER("column") FROM breakdown_sets WHERE set_name = ? AND "table" = ?',
                                               b["set"], table) or (None,))[0] == "CIPCODE"
            if (level and level[0] == "total" and not by_field) or (by_field and b.get("combine")):
                use = first
                if say(d, "majors kept first") not in plan["statements"]:
                    plan["statements"].append(say(d, "majors kept first"))
            elif by_field:
                plan["no_total"] = say(d, "majors no total")
        m["row"] = [p for p in m["row"] if p["column"].upper() != column.upper()] + [dict(column=column, code=use)]


def slice_tested(d, set_name, table, measure, fixed):
    """Is a breakdown tested at these fixed values (breakdown_slices)? A value that adds up codes (a subject, first and
    second majors: category_codes.csv `sum_of`) is tested when the set is tested at each of its codes: sums of parts
    that add up also add up (owner order 2026-12-08)."""
    choices = []
    for k, v in fixed.items():
        row = d.one('SELECT sum_of FROM dict_category_codes WHERE in_latest = \'yes\' AND "table" = ? AND UPPER("column") = ? '
                    "AND code = ? AND sum_of IS NOT NULL", table, k.upper(), v)
        choices.append([(k, x.strip()) for x in row[0].split(",")] if row else [(k, v)])
    for combo in itertools.product(*choices):
        ok = d.one('SELECT status FROM breakdown_slices WHERE set_name=? AND "table"=? AND measure=? AND slice=?',
                   set_name, table, measure, "; ".join(f"{k} = {v}" for k, v in combo))
        if not ok or ok[0] != "loaded":
            return False
    return True

def apply_readings(request, d, plan):
    """Apply the readings the user chose; ask where a measure term must ask; collect each term's statement."""
    for chosen in list(request["readings"]):
        fill_reading(request, d, chosen["term"], chosen["reading"])
    asked = {(r["term"], r["reading"]) for r in request["readings"]}
    for m in request["measures"]:                       # a reading used only when asked for (terms.csv only_when_asked):
        own = (d.one("SELECT own_column FROM dict_measures WHERE UPPER(\"table\" || '.' || variable) = UPPER(?)",
                     m["id"]) or ("",))[0] or m["id"]   # its measure, named without that reading, gives the term's default
        for term, reading in d.q("SELECT term, reading FROM dict_terms WHERE UPPER(measure) = UPPER(?) AND "
                                 "only_when_asked = 'yes' AND status = 'in use'", own):
            if (term, reading) in asked:
                continue
            default = d.one("SELECT reading, measure FROM dict_terms WHERE term = ? AND kind = 'measure' AND is_default = 'yes' "
                            "AND status = 'in use' ORDER BY rowid", term)
            if default:
                m["id"], m["row"] = default[1], []
                if all(r["term"] != term for r in request["readings"]):
                    request["readings"].append(dict(term=term, reading=default[0]))
    kept = []
    for m in request["measures"]:                       # two measures replaced by the same default are one
        if all(k["id"] != m["id"] or k["row"] != m["row"] for k in kept):
            kept.append(m)
    request["measures"] = kept
    match_readings(request, d)
    done = {r["term"] for r in request["readings"]}
    for m in request["measures"]:
        for (term,) in d.q("SELECT DISTINCT term FROM dict_terms WHERE measure=? AND kind='measure' AND status='in use'", m["id"]):
            rows = term_readings(d, term)
            if term not in done and any(x[6] == "yes" for x in rows):
                readings = list(dict.fromkeys(x[0] for x in rows if x[1] == "measure"))
                return outcome("clarify", question=f'"{term}" can mean different things. Which did you mean?',
                               options=[dict(label=r, request=with_reading(request, d, term, r)) for r in readings])
            chosen = next((r["reading"] for r in request["readings"] if r["term"] == term), None)
            statement = next((x[7] for x in rows if x[0] == chosen and x[7]), rows[0][7])   # the chosen reading's own
            when = d.one("SELECT statement_when FROM dict_terms WHERE term=? AND kind='measure' LIMIT 1", term)
            if when and when[0] == "chosen" and term not in done:
                statement = None                        # shown only when the model chose this term's reading
            if statement and statement not in plan["statements"]:
                plan["statements"].append(statement)
            shown = {x[2]: x[8] for x in rows if x[2]}
            m["shown_as"] = shown.get(m["id"])
    offer_readings(request, d, plan)
    return None


def match_readings(request, d):
    """A measure whose row matches exactly one reading of a term (the reading's measure and all of its condition) counts
    as that reading chosen, so the reading's statement and offer appear: instructional staff for faculty, research
    doctorates for an award level of 17. A row that matches none, or more than one, leaves the term as it was."""
    for m in request["measures"]:
        have = {(p["column"].upper(), str(p["code"])) for p in m["row"]}
        for (term,) in d.q("SELECT DISTINCT term FROM dict_terms WHERE measure=? AND kind='measure' AND status='in use'", m["id"]):
            if any(r["term"] == term for r in request["readings"]):
                continue
            fits = {x[0] for x in term_readings(d, term) if x[1] == "measure" and x[2] == m["id"] and row_from(x[3])
                    and all((c["column"].upper(), c["code"]) in have for c in row_from(x[3]))}
            if len(fits) == 1:
                request["readings"].append(dict(term=term, reading=fits.pop()))


def offer_readings(request, d, plan):
    """A term marked `always_ask = offer` (terms.csv) uses the reading chosen, or its default, and offers each other
    reading as a button under the answer (doctorates: research by default, professional practice offered). The other
    reading replaces only the rows the term sets; the rows the question named (a field of study) are kept."""
    for chosen in request["readings"]:
        rows = term_readings(d, chosen["term"])
        if not rows or rows[0][6] != "offer":
            continue
        columns = {c["column"].upper() for x in rows for c in row_from(x[3])}
        for reading in dict.fromkeys(x[0] for x in rows if x[0] != chosen["reading"] and x[1] == "measure"):
            r = copy.deepcopy(request)
            for m in r["measures"]:
                m["row"] = [p for p in m["row"] if p["column"].upper() not in columns]
            r["readings"] = [x for x in r["readings"] if x["term"] != chosen["term"]] + [dict(term=chosen["term"], reading=reading)]
            plan.setdefault("offers", []).append(dict(label=reading, request=r))


def level_defaults(request, d, plan):
    """A term whose default depends on the school, such as graduation rate by level: use it, or ask when schools mix."""
    named = {s["id"] for s in request["schools"]}
    covered = named if named and plan.get("group_defaulted") else \
        plan["members"] if plan["members"] is not None else named
    chosen = {r["term"] for r in request["readings"]}
    for m in request["measures"]:
        for (term,) in d.q("SELECT DISTINCT term FROM dict_terms WHERE measure=? AND default_for IS NOT NULL", m["id"]):
            if term in chosen:
                continue
            rows = term_readings(d, term)
            fits = {}
            for x in rows:
                if x[4] == "yes" and x[5] and x[1] == "measure":
                    inside = covered & d.members(x[5])
                    if inside:
                        fits.setdefault(x[2], set()).update(inside)
            if len(fits) == 1:
                m["id"] = next(iter(fits))
            elif len(fits) > 1:
                mixed = [x[0] for x in rows if x[6] == "mixed levels"]
                return outcome("clarify", question=f'These schools are of more than one level, and "{term}" differs by level. '
                               "Which do you want?", options=[dict(label=r, request=with_reading(request, d, term, r)) for r in mixed])
    return None


# ---------------------------------------------------------------- which schools
def scope(request, d, plan):
    """The schools a question covers: named groups, peers, or the national universe."""
    names = list(request["groups"])
    for r in request["readings"]:                       # a chosen reading that narrows or splits the group
        row = d.one("SELECT default_for, condition FROM dict_terms WHERE term=? AND reading=? AND kind='group'", r["term"], r["reading"])
        if row and row[1] == "only this group" and row[0]:
            names.append(row[0])
        elif row and row[1] == "split by level":
            request["operation"], request["split_by"] = "split", "level"
            plan["operation"] = "split"
    for name in list(names):                            # a group defined per school (its own comparison group) is "its peers"
        if d.one("SELECT kind FROM group_list WHERE group_name=?", name) == ("per school",):
            names.remove(name)
            if request["peers_of"] is None and request["schools"]:
                request["peers_of"] = request["schools"][0]["id"]
    if request["peers_of"] is not None:
        stop = peers(request, d, plan)
        if stop:
            return stop
    if not names and plan["members"] is None and (request["operation"] == "schools" or
                                                  (request["operation"] == "breakdown" and request["schools"])):
        return None                                     # named schools only: no group figure; a breakdown with no
                                                        # school and no group takes the default group, as any group figure
    chosen = next((r["reading"] for r in request["readings"] if r["term"] == "national universe"), None)
    universe, universe_statement = d.setting("national universe", chosen) if chosen else d.setting("national universe")
    if not names and plan["members"] is None:
        names = [d.setting("no group stated")[0]]
        plan["statements"].append(d.setting("no group stated")[1])
        plan["group_defaulted"] = True
    plan["group_names"] = list(names) + ([universe] if universe != "all" and universe not in names else [])
    members, parts = None, []
    for name in names:
        row = d.one("SELECT statement, caveat, status, word_note FROM group_list WHERE group_name=?", name)
        if row is None:
            return decline(d, "unknown group", request, what=name)
        statement, caveat, status, note = row
        if status == "decline":
            national = dict(text="the same figure for all U.S. schools",
                            request=without(request, groups=[g for g in request["groups"] if g != name]))
            return decline(d, "group not available", request, wanted=name, statement=statement,
                           closest=national if request["measures"] else None)
        found = d.members(name)
        members = found if members is None else members & found
        parts.append((statement or name).rstrip("."))
        if caveat:
            plan["caveats"].append(caveat)
        if note:
            plan["word_notes"].append(note)
    if members is not None:
        plan["members"] = members if plan["members"] is None else plan["members"] & members
    if universe != "all" and universe not in names:     # every group figure stays inside the national universe
        plan["members"] &= d.members(universe)
        plan["statements"].append(universe_statement)
    elif universe == "all":
        plan["statements"].append(universe_statement)
    plan["scope"] = "; ".join(([plan["scope"]] if plan["scope"] else []) + parts)
    plus = [u for u in request.get("plus_schools") or [] if d.one("SELECT 1 FROM directory WHERE UNITID = ? AND year = ?",
                                                                  u, d.year)]
    if plus:                                            # schools added to the list, even outside the group or the universe
        plan["plus"] = plus
        plan["members"] = (plan["members"] or set()) | set(plus)
        plan["scope"] = say(d, "group plus", group=plan["scope"], schools=" and ".join(d.name(u) for u in plus))
    return None


def peers(request, d, plan):
    """"Its peers": the school's own IPEDS comparison group by default; ask when it has none."""
    school = request["peers_of"]
    rows = d.q("SELECT reading, condition, is_default, statement FROM dict_terms WHERE term='peers' ORDER BY rowid")
    chosen = next((r["reading"] for r in request["readings"] if r["term"] == "peers"), None)
    has_group = school in d.members("Has an IPEDS comparison group")
    pick = next((x for x in rows if x[0] == chosen), None) or next((x for x in rows if x[2] == "yes" and has_group), None)
    if pick is None:
        others = [x[0] for x in rows if x[2] != "yes"]
        return outcome("clarify", question=f"{d.name(school)} has no IPEDS comparison group. Which schools should it be compared with?",
                       options=[dict(label=o, request=dict(copy.deepcopy(request), readings=request["readings"] +
                                                           [dict(term="peers", reading=o)])) for o in others])
    if pick[1] == "comparison group":
        plan["members"] = {u for (u,) in d.q("SELECT CGUNITID FROM CUSTOMCGIDS WHERE UNITID=? AND year=?", school, d.year)}
        plan["scope_name"] = f"{d.name(school)}'s own IPEDS comparison group"
        plan["scope"] = f"{plan['scope_name']} ({len(plan['members'])} schools)"
        plan["statements"].append(pick[3])
        plan["peer_members"] = set(plan["members"])     # in a trend, today's comparison group for every year
    elif pick[1] == "same state and sector":
        state, sector = d.one("SELECT STABBR, SECTOR FROM directory WHERE UNITID=? AND year=?", school, d.year)
        plan["members"] = {u for (u,) in d.q("SELECT UNITID FROM directory WHERE year=? AND STABBR=? AND SECTOR=? AND UNITID<>?", d.year,
                                              state, sector, school)}
        plan["scope"] = f"schools in the same state and sector as {d.name(school)}"
        plan["peer_members"] = set(plan["members"])
    else:
        return decline(d, "needs a comparison group", request)
    if not plan["schools"]:
        plan["schools"] = [dict(id=school, name=d.name(school))]
    return None


# ---------------------------------------------------------------- measures
def measure(m, d, year, trend=False):
    """One measure: its table, column, rows, period, unit, form, and the rate rows behind it. In a trend (`trend`), a
    measure IPEDS no longer collects is still read for the years it was collected."""
    if m["id"].startswith("rate:"):
        name = m["id"][5:]
        numerator, unit = d.one("SELECT numerator, unit FROM dict_rates WHERE rate=?", name)
        info = dict(id=m["id"], name=name, table=None, column=None, rows={}, unit=unit or "computed from counts",
                    definition=name, source=None, own_period=None, form=None, period_table=numerator.partition(".")[0])
    else:
        row = d.one('SELECT "table", variable, shown_name, unit, reporting_form, in_first_version, '
                    'period, long_description, statement FROM dict_measures WHERE "table" || \'.\' || variable = ?', m["id"])
        if row is None:
            return decline(d, "not found")
        table, column, name, unit, form, set_up, own_period, definition, said = row
        if d.one('SELECT 1 FROM dict_category_codes WHERE "table" = ? AND UPPER("column") = UPPER(?) AND in_latest = \'yes\'',
                 table, column):                        # a category column picks rows; it is never the figure shown
            summable = [u.strip() for u in (d.setting("summable units")[0] or "").split(",")]
            figures = d.q('SELECT "table" || \'.\' || variable, shown_name FROM dict_measures WHERE "table" = ? '
                          f"AND in_first_version = 'yes' AND unit IN ({', '.join('?' * len(summable))}) ORDER BY rowid LIMIT 4",
                          table, *summable)
            return outcome("row_choice", id=m["id"], name=name, table=table, figures=figures)
        if not d.one("SELECT 1 FROM measure_years WHERE measure = ? AND n_values > 0", m["id"]):
            return decline(d, "no values", what=name)   # in no year has any school a value: never "not found" or zero
        gone = retired(d, m["id"])
        if gone and not trend:                          # IPEDS collected it once: say when, and what replaced it
            return outcome("retired", id=m["id"], name=name, **gone)
        if set_up != "yes":                             # the nearest set-up measure of the same table, as an alternative
            near = d.one('SELECT "table" || \'.\' || variable, shown_name FROM dict_measures '
                         'WHERE "table"=? AND in_first_version=\'yes\' ORDER BY rowid LIMIT 1', table)
            return outcome("not_set_up", id=m["id"], name=name,
                           closest=dict(text=near[1], request=None, measure=near[0]) if near else None)
        source = d.one("SELECT source_table FROM _tables WHERE local_table=? AND year<=? ORDER BY year DESC", table, d.year)[0]
        info = dict(id=m["id"], name=name, table=table, column=column, rows={}, unit=unit, form=form,
                    definition=definition, source=source, own_period=own_period, period_table=table)
        if gone:
            info["retired"] = gone
        if said:                                        # a measure's own statement, shown whenever it is used
            info.setdefault("row_statements", []).append(said)
        given = rows_of(m)
        info["given"] = given
        keys = d.q('SELECT "column", default_code, default_label FROM row_keys WHERE "table"=?', table) if not gone else \
            [(c, v, None) for c, v in given.items()]    # a table no longer collected has no row keys today: the rows asked for
        decided = first_present(given, {k: v for k, v, _ in keys if v is not None})
        for column_, default, _ in keys:
            code = decided.get(column_.upper())
            if code is None:
                options = d.q('SELECT code, label FROM dict_category_codes WHERE in_latest = \'yes\' AND "table"=? AND "column"=? ORDER BY rowid',
                              table, column_)
                return outcome("need_row", name=name, column=column_, options=options)
            info["rows"][column_] = code
            said = d.one('SELECT statement FROM dict_category_codes WHERE in_latest = \'yes\' AND "table"=? AND "column"=? AND code=?', table, column_, code)
            if said and said[0]:
                info.setdefault("row_statements", []).append(said[0])
            if code != default:                         # a row the user asked for is named in "Interpreted as"
                info.setdefault("row_labels", []).append(row_label(d, table, column_, code))
    info["shown_as"] = m.get("shown_as")
    kind, period, caveat, flag = d.one('SELECT kind, period, caveat, parent_child_flag FROM dict_year_meaning WHERE "table"=?',
                                       info["period_table"])
    info.update(period=fill_years(info["own_period"] or period, d.year), period_pattern=info["own_period"] or period,
                period_kind=kind, caveat=caveat, rates=rate_rows(d, info),
                parent_child=[c.strip().partition(".")[2] for c in flag.split(";")] if flag else None)
    info["years"] = dict(held=True, missing=[])        # which of the years asked for are held
    if year and year.get("stated") and year.get("kind") != "latest" and not by_year(year):
        stated = set(re.findall(r"(?:19|20)\d\d", year["stated"]))
        shown = set(re.findall(r"(?:19|20)\d\d", info["period"] or "")) | {str(d.year)}
        if not stated:                                  # "last year", "recently": no year named, the latest is
            pass                                        # shown and its period stated (bug f24, 2026-12-02)
        elif not stated & shown:
            info["years"] = dict(held=False, missing=sorted(stated))
        elif not stated <= shown:
            info["years"] = dict(held=True, missing=sorted(stated - shown))
    return outcome("ready", measure=info)


def figure_question(request, m, got, d):
    """A category column was named as the figure: ask which figure of its table, keeping the rows asked for."""
    options = []
    for figure, label in got["figures"]:
        r = copy.deepcopy(request)
        for x in r["measures"]:                         # every use of the column, each with its own rows
            if x["id"] == m["id"]:
                x["id"] = figure
        options.append(dict(label=label, request=r))
    return outcome("clarify", question=say(d, "row choice", what=got["name"]), options=options)


def row_question(request, m, got):
    """Ask which category row, with each option a complete request."""
    options = []
    for code, label in got["options"][:12]:
        r = copy.deepcopy(request)
        target = next(x for x in r["measures"] if x["id"] == m["id"])
        target["row"] = [p for p in target["row"] if p["column"].upper() != got["column"].upper()] + [dict(column=got["column"], code=code)]
        options.append(dict(label=label, request=r))
    return outcome("clarify", question=f'"{got["name"]}" is reported by category. Which one?', options=options)


def rate_rows(d, info):
    """The counts behind a rate or average: one entry per rates.csv row."""
    by_name = info["id"].startswith("rate:")
    rows = d.q("SELECT rate, numerator, denominator, category_column, numerator_code, denominator_code, method, applies_to "
               "FROM dict_rates WHERE status NOT LIKE 'Pending%' AND " + ("rate=?" if by_name else "rate_measure=?"),
               info["name"] if by_name else info["id"])
    out = []
    for rate, num, den, cat, ncode, dcode, method, applies in rows:
        form = d.one('SELECT reporting_form FROM dict_measures WHERE "table" || \'.\' || variable = ?', num)
        out.append(dict(rate=rate, numerator=num, denominator=den, category=cat, numerator_code=ncode, denominator_code=dcode,
                        method=method, applies_to=applies, members=d.members(applies) if applies else None,
                        form=form[0] if form else None))
    return out


def group_method(plan, d):
    """How each measure becomes one figure for a group: a sum, or counts summed and then divided."""
    summable = {u.strip() for u in (d.setting("summable units")[0] or "").split(",")}
    forms_statement = d.setting("different reporting forms")[1]
    out = []
    for m in plan["measures"]:
        if m["rates"]:
            m["method"] = "rate"
            live = [r for r in m["rates"] if r["members"] is None or plan["members"] & r["members"]]
            m["rates"] = live or m["rates"]
            if len(live) > 1 and not m.get("parts"):    # a measure by kind of school already has its statement
                plan["statements"].append(forms_statement if any(r["form"] for r in live)
                                          else d.setting("kind of school", "Rate by kind of school")[1])
            out.append(m)
        elif m["unit"] in summable:
            m["method"] = "sum"
            out.append(m)
            if m["form"]:                               # the same concept on the other finance forms
                for (other,) in d.q("SELECT b.measure FROM dict_terms a JOIN dict_terms b ON a.term = b.term AND "
                                    "a.reading = b.reading AND a.shown_as = b.shown_as WHERE a.measure = ? AND b.measure <> ?",
                                    m["id"], m["id"]):
                    got = measure({"id": other, "row": []}, d, None)
                    if got["kind"] == "ready":
                        out.append(dict(got["measure"], method="sum"))
                if len(out) > 1 and forms_statement not in plan["statements"]:
                    plan["statements"].append(forms_statement)
        elif plan.get("combine") == "average" or plan["operation"] == "school_vs_group":   # a ratio with no counts: the
            # unweighted mean of the schools' percentages (owner decisions 2026-12-02: "average", and a school against a group)
            m["method"] = "unweighted"                  # schools' percentages, the ranking offered (2026-12-02)
            out.append(m)
            plan.setdefault("offers", []).append(dict(label=say(d, "ranking offer"),
                                                      request=without(plan["request"], operation="rank", sort=None,
                                                                      schools_shown=None)))
        else:
            return decline(d, "calculation average", plan["request"], what=m["name"], unit=m["unit"] or "a value",
                           closest=dict(text="each school's figure, ranked",
                                        request=without(plan["request"], operation="rank", sort=None)))
        if m["caveat"] and m["caveat"] not in plan["caveats"]:
            plan["caveats"].append(m["caveat"])
    plan["measures"] = out
    return None


def row_label(d, table, column, code):
    """A category row's label; a field of study (a row with a CIP level) also names its code: "Economics (CIP 45.06)"."""
    row = d.one('SELECT label, level, sum_of FROM dict_category_codes WHERE in_latest = \'yes\' AND "table"=? AND '
                'UPPER("column")=UPPER(?) AND code=?', table, column, code)
    if not row:
        return f"{column} {code}"
    if row[1] == "subject":                             # a subject names each of its codes (owner decision 9.7)
        return say(d, "field of study", label=row[0], code=" + ".join(x.strip() for x in row[2].split(",")))
    return say(d, "field of study", label=row[0], code=code) if row[1] in ("family", "series") else row[0]


def series_of(request, m, d, column):
    """For a set whose parts add up to their `parent` (a family's series): the family the request names, as the
    measure's row or a fixed value, and that family's series in the latest year. None when no family is named."""
    stated = {p["column"].upper(): p["code"] for p in request["breakdown"]["fixed"]}
    family = stated.get(column.upper()) or m.get("given", {}).get(column.upper())
    if not family or not d.one('SELECT 1 FROM dict_category_codes WHERE "table"=? AND UPPER("column")=? AND code=? AND '
                               "level = 'family'", m["table"], column.upper(), family):
        return None
    return family, d.q('SELECT code, label FROM dict_category_codes WHERE "table"=? AND UPPER("column")=? AND parent=? AND '
                       "breakdown_set=? AND in_latest = 'yes' ORDER BY code", m["table"], column.upper(), family,
                       request["breakdown"]["set"])


def side_by_side(request, plan, d, m, b):
    """A set whose parts are averages for parts of one population (step 5.3, net price by family income): each part
    becomes a measure, by kind of school as the total is (each kind's own part columns, measures.csv set_total), with
    its weighted-average rates row; the parts the request names, or all. Combined only when the request says so."""
    kinds = m.get("parts") or [m]
    rows = {}
    for k in kinds:
        if not d.one("SELECT 1 FROM breakdown_sets WHERE set_name=? AND \"table\"=? AND total=? AND status='loaded'",
                     b["set"], k["table"], k["column"]):
            return decline(d, "breakdown not tested", request, set=b["set"], what=m["name"],
                           closest=dict(text=f"{m['name']} without the breakdown", request=without(request, breakdown=None)))
        rows[k["column"]] = d.q('SELECT variable, part_label FROM dict_measures WHERE "table"=? AND breakdown_set=? AND '
                                "set_total=? ORDER BY rowid", k["table"], b["set"], k["column"])
    labels = [label for _, label in rows[kinds[0]["column"]]]
    named = [x for x in b.get("parts") or [] if x in labels]
    bands = []
    for i, label in enumerate(labels):
        if named and label not in named:
            continue
        parts = []
        for k in kinds:
            got = measure({"id": f"{k['table']}.{rows[k['column']][i][0]}", "row": []}, d, request["year"])
            if got["kind"] != "ready":
                return got
            parts.append(dict(got["measure"], applies_to=k.get("applies_to"), members=k.get("members"), shown_as=label))
        band = dict(parts[0], name=label, shown_as=label, parts=parts, rates=[r for p in parts for r in p["rates"]]) \
            if m.get("parts") else dict(parts[0], name=label)
        bands.append(band)
    return place_parts(request, plan, d, m, b, bands, labels, words=b["set"], total=m)


def place_parts(request, plan, d, m, b, bands, labels, words, total, small=False):
    """The parts of a side-by-side breakdown into the plan: over years, each part is a measure of its own; otherwise
    the breakdown, combined only over parts the request names and asks to combine. `words`: the terms.csv message
    rows' prefix for its wording."""
    named = [x for x in b.get("parts") or [] if x in labels]
    if is_trend(request["year"]):
        plan["measures"] = [dict(x, shown_as=f"{m['name']}, {x['name']}", name=f"{m['name']}, {x['name']}") for x in bands]
        plan["operation"] = request["operation"] = "group" if plan["members"] is not None and not plan["schools"] else "schools"
        return None
    plan["breakdown"] = dict(set=b["set"], stored_as="side by side", bands=bands, total=total, words=words,
                             fixed_labels=named if len(named) < len(labels) else [],   # the band(s) asked, named on the page
                             combine=bool(b.get("combine")) and len(bands) > 1 and bool(named), small=small,
                             unknown=[x for x in b.get("parts") or [] if x not in labels], labels=labels)
    if small:                                           # a part resting on few students says so (owner decision 2026-12-04)
        threshold = int(re.findall(r"\d+", d.setting("ranking guard")[0])[0])
        plan["small_cohort"] = dict(threshold=threshold, text=d.setting("small cohort")[1])
    return None


def rate_breakdown(request, plan, d, m, b):
    """A rate computed from counts (completers over cohort: the numerator and denominator are one count column at
    two codes) broken down by a tested count set of that column (step 5.3, graduation rates by group): each part's
    rate is its own completers over its own cohort, the same students. Returns False when the request is not one."""
    rates = m.get("rates") or []
    if not rates or m.get("parts") or any(r["method"] != "sum of counts" for r in rates):
        return False
    table = rates[0]["numerator"].partition(".")[0]
    at = lambda rows, v: [dict(r, numerator=f"{table}.{v}", denominator=f"{table}.{v}") for r in rows]
    if len({r["numerator"] for r in rates}) == 1 and all(r["numerator"] == r["denominator"] for r in rates):
        columns, column = True, rates[0]["numerator"].partition(".")[2]   # one count column at two codes: a columns set
        if not d.one("SELECT 1 FROM breakdown_sets WHERE set_name=? AND \"table\"=? AND stored_as='columns' AND total=? "
                     "AND status='loaded'", b["set"], table, column):
            return False
        parts = d.q('SELECT variable, COALESCE(part_label, plain_name, title) FROM dict_measures WHERE "table"=? AND '
                    "breakdown_set=? AND set_total=? ORDER BY rowid", table, b["set"], column)
    else:                                       # every count at one code of a category column (Outcome Measures): a
        columns, (cat, code) = False, (rates[0]["category"], rates[0]["numerator_code"])   # rows set of that column, tested for
        if not cat or any((r["category"], r["numerator_code"], r["denominator_code"]) != (cat, code, code) for r in rates):
            return False                                                       # every count the rate reads
        counts = {p.strip().partition(".")[2].upper() for r in rates for k in ("numerator", "denominator")
                  for p in r[k].split("+")}
        tested = {x.upper() for (x,) in d.q("SELECT measure FROM breakdown_sets WHERE set_name=? AND \"table\"=? AND "
                                             "stored_as='rows' AND \"column\"=? AND total=? AND status='loaded'",
                                             b["set"], table, cat, str(code))}
        if not counts <= tested:
            return False
        parts = d.q('SELECT part, label FROM breakdown_parts WHERE set_name=? AND "table"=? ORDER BY rowid', b["set"], table)
        at = lambda rows, v: [dict(r, numerator_code=v, denominator_code=v) for r in rows]
    labels = [label for _, label in parts]
    named = [x for x in b.get("parts") or [] if x in labels]
    beside = d.setting("message", f"{m['name']}: shown beside")[1]     # a second rate at the same codes beside each
    extra = rate_rows(d, dict(id=f"rate:{beside}", name=beside)) if beside and parts and not columns else []   # part
    pair = lambda x, v=None: dict(x, beside=dict(x, rates=at(extra, v) if v else extra)) if extra else x
    bands = [pair(dict(m, id=f"{m['id']}:{v}", name=label, shown_as=label, column=None, rates=at(rates, v)), v)
             for v, label in parts if not named or label in named]
    return place_parts(request, plan, d, m, b, bands, labels, words=f"{table} rates", small=True,
                       total=pair(dict(m, column=None)))   # the total from the same counts as its parts


def breakdown(request, plan, d):
    """A named, tested breakdown set, at the fixed values the request asks for."""
    m, b = plan["measures"][0], request["breakdown"]
    rated = rate_breakdown(request, plan, d, m, b)
    if rated is not False:
        return rated
    kind = d.one('SELECT set_kind FROM dict_measures WHERE "table"=? AND breakdown_set=? AND set_kind IS NOT NULL',
                 m["table"], b["set"])
    if kind and kind[0] == "side by side":
        return side_by_side(request, plan, d, m, b)
    row = d.one('SELECT stored_as, "column", total, fixed FROM breakdown_sets WHERE set_name=? AND "table"=? '
                "AND (measure=? OR stored_as='columns') AND status IN ('loaded', 'additive')", b["set"], m["table"], m["column"])
    if row is None:
        return decline(d, "breakdown not tested", request, set=b["set"], what=m["name"],
                       closest=dict(text=f"{m['name']} without the breakdown", request=without(request, breakdown=None)))
    stored_as, column, total, fixed = row
    parts = d.q('SELECT part, label FROM breakdown_parts WHERE set_name=? AND "table"=?', b["set"], m["table"])
    asked = {x.lower() for x in b.get("parts") or []}
    if asked & {label.lower() for _, label in parts}:   # the parts asked for, never all of them (owner order 2026-12-09)
        parts = [(p, label) for p, label in parts if label.lower() in asked]
    if total == "parent":                               # a family's series: the family is the total (built from `parent`)
        found = series_of(request, m, d, column)
        if found is None:
            return decline(d, "series needs a field", request, set=b["set"])
        total, parts = found
        b = dict(b, fixed=[p for p in b["fixed"] if p["column"].upper() != column.upper()])
    info = dict(set=b["set"], stored_as=stored_as, column=column, total=total, parts=parts, fixed={})
    if stored_as == "rows":
        defaults = {k.strip().upper(): v.strip() for k, _, v in (x.partition("=") for x in (fixed or "").split(";")) if k.strip()}
        stated = {p["column"].upper(): p["code"] for p in b["fixed"]}
        decided = {k: v for k, v in m.get("given", {}).items() if k != column.upper()}
        layered = first_present(stated, decided, defaults)
        info["fixed"] = {k: str(layered[k]) for k in list(defaults) + [k for k in stated if k not in defaults]}
        info["fixed"].pop(column.upper(), None)        # the set's own column is broken down, never held at one value
        if info["fixed"] and not slice_tested(d, b["set"], m["table"], m["column"], info["fixed"]):
            info["untested"] = True                     # shown, with a note where the parts and the total truly differ
        for key in list(m["rows"]):                     # the set's own column and fixed columns replace the defaults
            if key.upper() == column.upper() or key.upper() in info["fixed"]:
                del m["rows"][key]
    named = [(column, total)] if row[2] == "parent" else []      # a family's series: the family, unless already named
    labels = [row_label(d, m["table"], k, v) for k, v in named + list(info["fixed"].items())
              if d.one('SELECT 1 FROM dict_category_codes WHERE in_latest = \'yes\' AND "table"=? AND UPPER("column")=UPPER(?) '
                       'AND code=?', m["table"], k, v)]  # a code with no dictionary row is not named, as before
    info["fixed_labels"] = [label for label in labels if label not in m.get("row_labels", [])]
    info["no_total"] = plan.get("no_total")             # first and second majors across fields: no total
    plan["breakdown"] = info
    return None


def rank_plan(request, plan, d):
    limit = (request["sort"] or {}).get("limit")
    if not limit:
        number, statement = d.setting("top with no number")
        limit = int(number)
        plan["statements"].append(statement)
    plan["sort"] = dict(order=(request["sort"] or {}).get("order") or "highest", limit=limit)
    if plan["measures"][0]["rates"]:
        chosen = next((r["reading"] for r in request["readings"] if r["term"] == "ranking guard"), None)
        condition, statement = d.setting("ranking guard", chosen) if chosen else d.setting("ranking guard")
        plan["guard"] = int(re.findall(r"\d+", condition)[0])
        plan["statements"].append(statement)
    plan["statements"].append("Schools with no value, or a value of zero or below, are left out of the ranking.")
    plan["empty_ranking"] = d.setting("empty ranking")[1]
