"""Step 3, Interpret: the one model call.

The model is shown the shortlist for this question, the conversation so far (the last turns in short form, each with
its complete request: change A, owner decision 2026-12-02), the offers open, and the question, each shortlist item
with a short tag. It returns one
structured reply in tags (request.reply_schema, built for this question), enforced by the API's
structured output; code maps the tags back to real IDs. It never writes SQL and never produces a number.

The call itself is passed in (`call`), so tests use saved replies and never reach the API.
"""
import json
import time

import config
from path.request import COMPARISONS, OPERATIONS, REPLY_SCHEMA, from_wire, to_wire

INSTRUCTIONS = """You read questions about U.S. colleges for an app that answers them from IPEDS data.
You do not answer the question. You turn it into one structured reply that code will run.

Rules:
- Every item in the SHORTLIST has a tag (M1 measure, S1 school, G1 group, R1 category row, B1 breakdown set,
  T1 term reading, O1 outside-IPEDS topic, C1 explanation, D1 glossary entry). Answer with tags only. If what the question needs has no tag,
  decline and say what is missing.
- Leave a field empty when it does not apply: "" for a tag, a choice or text, 0 for a number, an empty list. Fill only the parts the kind you choose needs.
- Choose kind, and fill `requests` to match:
  request: one complete request. Write a follow-up in full: copy from the last REQUEST in the CONVERSATION every
        part the user did not change, and change only what they changed ("add Northeastern", "now for Texas", "rank
        them", "show each year", "add them up"). "Go back", "as before": write that earlier REQUEST again.
        "Those schools", "them", "their average", "which of those": the schools in the last LISTED line, else in
        the CONVERSATION. Schools named to compare a school with join it. A school or group named with no figure
        ("tell me about Stanford"): kind request, measures empty.
        A year given as an entering cohort does not carry to a figure of another kind.
        Keep a scope the user does not change; widen it when they do ("all public 2-year colleges" after Colorado
        ones means nationally).
  options: two or three reasonable readings, each a complete request with a short label. A change made while options
        are open ("show 2023-24") gives the options again with that change.
  choose: the user takes an offer ("yes", "do that", "the first one", "both"): its 0-based numbers from OFFERS OPEN,
        or chosen empty if none is open.
  decline: the question cannot be run as asked. Put in `requests` the one request you would have made, as far as
        the question allows (its school, group, measure and year), so a follow-up can change it. Set `missing`:
        measure (no listed measure fits), group, calculation, breakdown, not a data question, other.
        Never decline, or add a note or outside topic, for the years asked: write them as named;
        the app checks which years it holds. Use "not in IPEDS" only with an outside-IPEDS topic (O tag) in the request;
        never decide on your own that IPEDS lacks something: if nothing listed fits, use measure.
        If the question as a whole is about an outside-IPEDS topic (O tag), the request names no measure.
        If only one part of the question is outside IPEDS and another part can be answered, do not decline:
        return a request for the part that can be answered, with the O tag in outside.
  answer_about: the user asks about the last answer or decline ("is that a total?", "why not?", "where can I find
        that?"): the reply in say, requests empty. "What can you show instead?" is choose, from OFFERS OPEN.
  search: nothing on the SHORTLIST fits (a measure, group or school): in search_words, a few plain words for the
        missing item only ("total fall enrollment", "community colleges", "University of Missouri"). The app shows the
        shortlist again with what it found first. Before declining for want of an item.
- say: at most two plain sentences, for answer_about and for a decline (why, and what can be shown instead);
  otherwise empty. A statement about what IPEDS does or does not collect needs the O, C or D tag it comes from
  in say_from.
- Operations: {operations}
- measures: pick the measure that matches. For a multi-row measure, name a category row (R tag listed for that
  measure) only when the user asks for one, such as transfer-in students; otherwise leave `row` empty and the app
  uses the overall total. A measure lists its categories (such as full-time/part-time or level) with their R tags.
  When the user asks for several categories of one measure ("full-time and part-time", "undergraduates"), list the
  measure once per category, each with its R tag; a breakdown keeps the category the user asked for in `row`.
- breakdown: use a breakdown set (B tag) listed for the measure you chose. A set listed "through the detailed table"
  also works for that measure.
- TERMS: a term lists its readings, each with a T tag. If the user said which reading they mean, put its tag in `readings`.
  If the user named a specific reading (such as the overall 150% rate), always give its T tag.
  If the term says "always ask" and the user did not say, return options, one per reading.
  Otherwise use the reading marked default. A question naming one measure of a reading ("bachelor's degrees") gives
  that measure only, with no T tag: a T tag brings in all of its reading's measures.
- schools: each name as written, with its S tag if the shortlist clearly has that school. A short name that means
  one school (UConn, UMich, Purdue, Northeastern) is that school. A name several schools share ("BU", "U of M") or no
  listed school has ("RTI"): "", never another school's tag; the app offers the nearest names. In a decline too.
  A UNITID the user types (a six-digit number): the number as the name, tag "".
- groups: G tags.
- A question naming its own schools or group replaces the previous ones, unless the user says to add them.
- plus_schools: schools added to a group's list ("the Ivies plus MIT and Stanford"): the group in groups, the added
  schools' S tags in plus_schools.
- Figures over years that name no figure ("show a 10-year trend"): the figure from the CONVERSATION if it has one;
  otherwise kind request, measures empty, with the years.
- schools_shown: each ("by school", "do not combine"), total ("combined", "all together"), average ("average",
  "mean per school"); empty if the user does not say.
- years_shown: each ("every year", "a trend", "how has it changed since 2015"), sum ("add them up"), average ("yearly
  average"), change ("how much did it change", "the change between 2015 and 2024"), one; empty if the user does not say.
- majors: second ("second majors only"), both ("include second majors"); empty otherwise.
- several: one message asking two things ("which years do you have... and compare the latest year"): one complete
  request each, in order.
- "its peers" or "peer institutions": set peers_of to the school's S tag, with operation school_vs_group.
- conditions: value is a number or a category code, written as text.
- year: copy the year as the user stated it, or leave it empty. Set kind only if the user said (fall, fiscal year, ...).
  For "the latest" or "the most recent year", leave stated empty and set kind to latest.
  span says whether the question is about one year or a period:
    one year: a single year, however written ("2023", "2022-23", "fall 2024", "the 2016 entering cohort"), or none;
    from a year on: "since 2015", "from 2018 on" (start). "How has it changed since 2015" is every year from 2015 on
      (years_shown each), never only the first and last year;
    a range of years: "2015 through 2024", "between 2016 and 2020", "2014-15 to 2023-24" (start and end);
    the last N years: "the last five years", "a 10-year trend" (last);
    the change between two years: "how did it change from 2015 to 2024" (start and end).
    A trend or change with no years named ("how has it changed", "over time"): a range of years, start 0 and end 0.
  start and end are calendar years as the user named them, never shifted for a measure reported a year behind:
  "2023-24" is start 2023 and end 2024 for every measure. For one year, start is that year (0 if none was named).
  For a ranking or a list over a period, the figure is the change between the first and last year, and a condition
  ("lost enrollment", "grew by more than 1,000") applies to that change. For a group over time, membership is "each year" unless the user asks
  for today's schools only ("today").
- define and data_exists: put the matching measures in measures, or the outside-IPEDS topic (O tag) in outside.
  A question about which years are held ("which years do you have for net price?") is data_exists, with its schools
  or group if it names them.
- C (explanation) and D (glossary) tags only for define, when the user asks what a word means ("what is an adjusted
  cohort?"). For define: the C and D tags in
  explain, and the measure in measures if the word is one. Only if no C, D or M tag explains it, a short general
  explanation (at most three sentences) in general: no numbers, nothing about whether IPEDS collects it.
  For a broad topic ("admissions", "finance", "faculty"), list every shortlist measure that belongs to it.
  Only if no listed measure belongs to the topic, put the user's topic in plain words in topic.
"""


TURNS_SHOWN = 5                                         # earlier turns shown in full (owner decision 9.1)
SAID = {"answer": "answered", "clarify": "asked", "picker": "asked which school", "decline": "declined",
        "many": "answered in parts", "about": "explained", "failure": "could not read it", "wrong_reading": "could not read it"}


def conversation(turns, offers, tags):
    """The conversation so far: older turns one line each, the last TURNS_SHOWN in full (the question, the complete
    request in this question's tags, what the app did), then the offers open, numbered."""
    older, recent = turns[:-TURNS_SHOWN], turns[-TURNS_SHOWN:]
    lines = []
    if older:
        lines += ["EARLIER TURNS (oldest first):"] + [f"  {t['question']} -> {SAID.get(t['kind'], t['kind'])}" for t in older]
    if recent:
        lines.append("CONVERSATION (oldest first; each REQUEST is complete):")
        for t in recent:
            lines += [f"  USER: {t['question']}",
                      "  REQUEST: " + (json.dumps(to_wire(t["request"], tags)) if t.get("request") else "none"),
                      f"  APP {SAID.get(t['kind'], t['kind'])}: {t['text']}"]
            back = {key: tag for tag, (kind, key) in tags.items() if kind == "schools"}
            listed = [f"{back[u]} {n}" for u, n in t.get("listed") or [] if u in back]
            if listed:                                  # the schools the answer listed (P3), as tags
                lines.append("  LISTED: " + "; ".join(listed))
    lines.append("OFFERS OPEN: " + ("; ".join(f"{i}: {o['label']}" for i, o in enumerate(offers)) if offers else "none"))
    return lines


def render(short, question, searches=None, searches_left=0, turns=(), offers=()):
    """The shortlist and conversation as plain text for the model, in tags. Returns (text, words per part)."""
    parts = {}
    def section(name, lines):
        parts[name] = lines
    rows = []
    for m in short["measures"]:
        flag = (f" | no longer collected: IPEDS collected it {m['retired']}" if m.get("retired")
                else " | not set up in this app yet" if not m["set_up"] else "")
        b = (f" | breakdowns: {', '.join(m['breakdowns'])}" if m["breakdowns"] else "") + \
            (f" | breakdowns through the detailed table, held at {m.get('detail_held') or 'this measure'}: "
             f"{', '.join(m['breakdowns_via_detail'])}" if m["breakdowns_via_detail"] else "")
        cats = "".join(f" | categories by {c['column']} (default: {c['default']}): {', '.join(c['tags']) or 'none shortlisted'}"
                       for c in m.get("categories", []))
        also = (f" | also by subgroup, not listed (search for one if asked): {', '.join(m['variants'][:12])}"
                if m.get("variants") else "")
        codes = f" | codes: {'; '.join(m['codes'])}" if m.get("codes") else ""
        codes += (f" | counts only these fields of study: {'; '.join(m['fields'])} (another field: put its R row anyway; "
                  "the app explains)") if m.get("fields") else ""
        rows.append(f"  {m['tag']} | {m['name']} | {m['period'] or ''} | {m['unit'] or ''}{codes}{cats}{b}{also}{flag}")
    section("measures", ["Measures (tag | name | period | unit):"] + rows)
    rows = []
    for t in short["terms"]:
        rows.append(f"  {t['term']}" + (" (always ask)" if t["always_ask"] == "yes" else ""))
        for r in t["readings"]:
            extra = " | default" + (f" for {r['default_for']}" if r["default_for"] else "") if r["is_default"] == "yes" else ""
            when = " | offered when a group mixes levels" if r["when"] else ""
            uses = f" | {', '.join(r['measure_tags'])}" if r["measure_tags"] else ""
            only = " | used only when the question asks for it specifically" if r.get("only") else ""
            rows.append(f"    {r['tag']} | {r['reading']}{uses}{extra}{when}{only}")
    section("terms", ["Terms (tag | reading):"] + rows)
    section("schools", ["Schools (tag | name | city, state | also called):"] +
            [f"  {s['tag']} | {s['name']} | {s['city']}, {s['state']} | {s['alias'] or ''}" for s in short["schools"]])
    section("groups", ["Groups (tag | name | definition):"] +
            [f"  {g['tag']} | {g['name']} | {(g['statement'] or '')[:120]}" + (" | not available" if g["status"] == "decline" else "")
             for g in short["groups"]])
    section("rows", ["Category rows (tag | label | for measures):"] +
            [f"  {r['tag']} | {r['label']} | {', '.join(r['for'])}" for r in short["rows"]])
    section("sets", ["Breakdown sets (tag | set | for measures | held at):"] +
            [f"  {s['tag']} | {s['set']} | {', '.join(s['for'])} | {s.get('held') or 'the measure row chosen'}" +
             (f" | {s['parts']}" if s.get("parts") else "") for s in short["sets"]])
    section("outside", ["Outside IPEDS (tag | topic):"] + [f"  {o['tag']} | {o['topic']}" for o in short["outside"]])
    section("explain", ["Explanations, for define only (tag | concept or glossary term | start of the text):"] +
            [f"  {c['tag']} | {c['concept']} | {c['explanation'][:100]}" for c in short.get("concepts", [])] +
            [f"  {g['tag']} | {g['term']} | {g['definition'][:100]}" for g in short.get("glossary", [])])
    convo = conversation(list(turns), list(offers), short["tags"])
    for s in searches or []:
        convo.append(f"YOUR SEARCH: {s['words']!r} found " + (", ".join(f"{len(v)} {k}" for k, v in s["added"].items())
                                                                  or "nothing new") + " (listed first above)")
    convo.append(f"SEARCHES LEFT: {searches_left}")
    section("conversation", convo)
    section("question", ["QUESTION: " + question])
    order = ["measures", "terms", "schools", "groups", "rows", "sets", "outside", "explain", "conversation", "question"]
    text = "\n".join(["SHORTLIST"] + [line for name in order for line in parts[name]])
    return text, {name: len(" ".join(parts[name]).split()) for name in order}


def check(reply):
    """The parts a reply of each kind must carry. Returns a problem, or None."""
    if reply["kind"] == "search" and not reply.get("search_words"):
        return "a reply of kind search came without search words"
    needs = {"request": "request", "decline": "decline"}
    if reply["kind"] in needs and not reply.get(needs[reply["kind"]]):
        return f"a reply of kind {reply['kind']} came without its {needs[reply['kind']]}"
    if reply["kind"] == "options" and len(reply.get("options") or []) < 2:
        return "a reply of kind options came with fewer than two options"
    if reply["kind"] == "several" and len(reply.get("several") or []) < 2:
        return "a reply of kind several came with fewer than two requests"
    return None


MAX_SEARCHES = 2                    # the model's own searches per question (owner decision, 2026-11-24)
INSTRUCTION_WORDS = 1520            # the prompt's two limits (owner decision 2026-12-03, replacing the one 2,500-word limit):
                                    # the instructions, strictly (tests/test_path.py); and the shortlist, measured across
SHORTLIST_FLAG_90TH = 4000          # each run's questions: flagged when its 90th percentile passes this (scripts/prompt_size.py)


RETRY_WAIT = 2.0                                    # seconds before the one retry after an API failure
RETRY_AFTER_WAIT = ("APIConnectionError", "InternalServerError", "OverloadedError", "RateLimitError",
                    "ServiceUnavailableError", "APIStatusError")


def one_call(system, user, model, schema, short, call, meta):
    """One model call with one retry. Returns the reply in code form, or None (meta["error"] says why)."""
    meta["calls"] += 1
    reply = None
    for _ in range(2):                              # one retry, then a plain failure
        meta["attempts"] += 1
        try:
            text, usage = call(system, user, model, schema)
            for key in ("input_tokens", "output_tokens", "cache_write_tokens", "cache_read_tokens"):
                meta[key] += usage.get(key, 0)
            meta["raw_reply"] = json.loads(text)
            reply = from_wire(meta["raw_reply"], short["tags"])
            problem = check(reply)
            if problem:
                raise ValueError(problem)
            meta["error"] = None
            return reply
        except Exception as e:                      # any failure is recorded and retried once
            reply, meta["error"] = None, f"{type(e).__name__}: {e}"
            if type(e).__name__ == "APITimeoutError":   # past the time limit: no second wait
                break
            if meta["attempts"] == 1 and type(e).__name__ in RETRY_AFTER_WAIT:
                time.sleep(RETRY_WAIT)                  # a busy or failed API: one retry, about 2 s later (owner, 2026-11-26)
    return reply


def call_api(system, user, model, schema):
    """One call to the Anthropic API with the reply held to this question's shape. Returns (reply text, usage)."""
    import anthropic
    client = anthropic.Anthropic(timeout=config.CALL_SECONDS, max_retries=0)   # key from ANTHROPIC_API_KEY; the time limit
    response = client.messages.create(              # the instructions and the reply shape are the same for every
        model=model, max_tokens=8000,                   # question, so they are cached; only the shortlist changes
        system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": user}],
        output_config={"format": {"type": "json_schema", "schema": schema}, "effort": config.INTERPRET_EFFORT})
    if response.stop_reason in ("refusal", "max_tokens"):
        raise ValueError(f"the model stopped early ({response.stop_reason})")
    text = next(b.text for b in response.content if b.type == "text")
    u = response.usage
    return text, {"input_tokens": u.input_tokens, "output_tokens": u.output_tokens,
                  "cache_write_tokens": u.cache_creation_input_tokens or 0, "cache_read_tokens": u.cache_read_input_tokens or 0}


def interpret(question, short, call=None, model=None, search=None, turns=(), offers=()):
    """Returns (reply, meta). On two failed attempts the reply is None and meta["error"] says why.

    `search` (words -> (shortlist, added)) is the app's own search. When the model replies with kind "search", the
    search runs on its words and the model is asked again with the longer shortlist, at most MAX_SEARCHES times. The
    reply's tags are read against the shortlist of the last call; meta["short"] is that shortlist, and
    meta["searches"] records each search (its words, what it added, and its seconds)."""
    model = model or config.INTERPRET_MODEL
    call = call or call_api
    system = INSTRUCTIONS.format(operations="; ".join(f"{k}: {v}" for k, v in OPERATIONS.items()),
                                 comparisons=", ".join(COMPARISONS))
    schema = REPLY_SCHEMA
    meta = {"model": model, "attempts": 0, "calls": 0, "input_tokens": 0, "output_tokens": 0, "cache_write_tokens": 0,
            "cache_read_tokens": 0, "error": None, "searches": [], "search_seconds": 0.0}
    start = time.time()
    while True:
        left = MAX_SEARCHES - len(meta["searches"]) if search else 0
        user, parts = render(short, question, meta["searches"], left, turns, offers)
        meta.update(prompt_words=len((system + user).split()), system=system, user=user,
                    prompt_parts=dict(instructions=len(system.split()), **parts, schema_characters=len(json.dumps(schema))))
        reply = one_call(system, user, model, schema, short, call, meta)
        if not (reply and reply["kind"] == "search"):
            break
        if left <= 0:                               # a search asked for when none are left: nothing on the shortlist fits
            reply = dict(kind="decline", search_words=None, request=None, edit=None, options=[], chosen=[],
                         decline=dict(reason="nothing found after the searches allowed", wanted=reply["search_words"],
                                      missing="measure", closest="", about=None), unknown_tags=[])
            break
        t0 = time.time()
        short, added = search(reply["search_words"])
        seconds = round(time.time() - t0, 2)
        meta["search_seconds"] += seconds
        meta["searches"].append(dict(words=reply["search_words"], added=added, seconds=seconds))
    meta["short"] = short
    meta["search_seconds"] = round(meta["search_seconds"], 2)
    price_in, price_out = config.PRICES.get(model, (0, 0))
    meta["cost_usd"] = round((meta["input_tokens"] * price_in + meta["cache_write_tokens"] * price_in * 1.25 +
                              meta["cache_read_tokens"] * price_in * 0.1 + meta["output_tokens"] * price_out) / 1e6, 6)
    meta["seconds"] = round(time.time() - start, 2)
    return reply, meta
