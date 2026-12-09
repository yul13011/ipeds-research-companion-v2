"""Runs the steps in order for one question. The only thing the page calls.

    ask()          a typed question: shortlist, interpret (the model call), resolve, fetch, show
    summarize()    the written summary of an answer (a second model call), checked against its table
    status()       the status line's words for a step (terms.csv message rows "status ...")
    choose()       an option button: runs that option's request directly, with no model call
    take_offer()   a button offered under an answer ("Today's schools only"): runs its request, with no model call
    pick_school()  the school picker: fills in the school and runs the request, with no model call
    cancel()       the school picker's Cancel: nothing runs, and the waiting request is dropped
    stop_on()      the page's Stop button (P5): a data query running on this thread stops when the event is set

`state` is the conversation, kept by the page: "history" (requests answered, oldest first),
"pending" (options on screen), "offers" (buttons under the answer), "picker" (a request waiting for a school) and
"memory" (each turn in short form, for the model: Part A change A, owner decision 2026-12-02). Every log line carries the
conversation's identifier and the turn number, so one conversation's turns can be read together.
"""
import sqlite3
import threading
import time
import uuid
from contextlib import contextmanager

import config
from path import fetch, interpret, resolve, show, shortlist, summary
from path import request as rq


def connect(db_path):
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


def release(db, year=None):
    """The release a year's figures come from, and whether it is provisional or final: {year, release, status}."""
    try:
        row = db.execute("SELECT year, release, status FROM _releases WHERE year = COALESCE(?, (SELECT MAX(year) FROM _releases))",
                         (year,)).fetchone()
    except sqlite3.OperationalError:                    # a database built before releases were recorded
        row = None
    if row is None:
        name = db.execute("SELECT release FROM _tables ORDER BY year DESC LIMIT 1").fetchone()[0]
        row = (None, name, "provisional" if "Provisional" in name else "final")
    return dict(zip(("year", "release", "status"), row))


def turn(state):
    """The conversation's identifier (made on its first turn; a cleared conversation gets a new one) and this turn's number."""
    state.setdefault("conversation_id", uuid.uuid4().hex[:12])
    state["turns"] = state.get("turns", 0) + 1
    return dict(conversation=state["conversation_id"], turn=state["turns"])


_STOP = threading.local()                               # the page's Stop event for the question on this thread


@contextmanager
def stop_on(event):
    """P5: while the page runs a question on its own thread, Stop sets `event` and a running data query stops."""
    _STOP.event = event
    try:
        yield
    finally:
        _STOP.event = None


def timed(step, plan, db, seconds=None):
    """Run a data step under the time limit (config.QUERY_SECONDS, Issue 9). SQLite checks the clock while a query
    runs and stops it once the limit has passed, or once the page's Stop is pressed (P5); then the result is None.
    The connection stays usable."""
    deadline = time.monotonic() + (seconds or config.QUERY_SECONDS)
    stop = getattr(_STOP, "event", None)
    db.set_progress_handler(lambda: time.monotonic() > deadline or bool(stop and stop.is_set()), 10_000)
    try:
        return step(plan, db)
    except sqlite3.OperationalError as e:
        if "interrupted" in str(e):
            return None
        raise
    finally:
        db.set_progress_handler(None, 0)


LISTED = 25                                             # schools kept from each answer for "those" (owner, P3)


def remember(state, question, out, page):
    """One turn in short form for the conversation the model sees: the question, the complete request behind the
    answer, what the app did (with "Interpreted as" or its message, cut short), the offers it made, and the schools
    the answer listed (up to LISTED). `sources` (the answer's cells and notes) is for checking the next turn's `say`
    and is never shown to the model."""
    parts = page.get("pages") or [page]
    text = " / ".join((p.get("interpreted") or p.get("message") or "")[:200] for p in parts)
    request = out.get("request") or next((o.get("request") for o in out.get("outcomes") or [] if o.get("request")), None)
    sources = [x for p in parts for x in summary.sources_of(p) + [p.get("message") or ""]]
    listed = [x for p in parts for x in p.get("listed") or []][:LISTED]
    state.setdefault("memory", []).append(dict(question=question, request=request, kind=page["kind"], text=text,
                                              offers=[o["label"] for o in resolve.open_offers(state)], listed=listed,
                                              sources=sources, asks=out.get("asks")))


def checked_say(reply, state, page, row):
    """Change B: the model's short reply on the page when it passes the check (summary.check_say), else dropped and
    logged; a question about the last answer then shows the code's own message."""
    if not reply or not reply.get("say"):
        return
    memory = state.get("memory") or []
    sources = (memory[-1].get("sources") or [] if memory else []) + \
        [x for p in page.get("pages") or [page] for x in summary.sources_of(p) + [p.get("message") or ""]]
    declines = page.get("kind") == "decline" and (not page.get("about") or bool(state.get("last_decline")))   # a decline,
    # or a reply explaining the last decline: a claim about what IPEDS has (owner order 2026-12-08); a question, or a
    # reply about the figures of the last answer, keeps the checks above
    text, dropped = summary.check_say(reply["say"], reply.get("say_from"), reply.get("say_unknown"), sources, declines)
    row["say"], row["say_dropped"] = reply["say"], dropped
    if text and page.get("about"):
        page["message"] = text
    elif text:
        page["say"] = text


def finish(out, state, db, log, row):
    """Turn a resolve outcome into what the page shows, update the conversation, and write the logs."""
    if out["kind"] == "many":                           # several answers: each part's outcome and request in the log
        parts = [dict(row, part=i) for i in range(len(out["outcomes"]))]
        pages = [finish(o, state, db, log, p) for o, p in zip(out["outcomes"], parts)]
        row.update(outcome="many", parts=[{k: p.get(k) for k in ("part", "outcome", "request", "rows", "interpreted", "had_value")}
                                         for p in parts])
        empty = [i for i, p in enumerate(parts) if p.get("outcome") == "ready" and not p.get("had_value")]
        if out.get("split") == "measures" and empty and any(p.get("had_value") for p in parts):   # a measure with no
            said = [fetch.say(db, "measure no value", what=out["names"][i])   # value
                    for i in empty]                                     # beside one with data: one line, not a
            pages = [p for i, p in enumerate(pages) if i not in empty]          # table of "no value" (owner, 2026-12-09)
            pages[0]["notes"] = said + (pages[0].get("notes") or [])
        return pages[0] if len(pages) == 1 else dict(kind="many", pages=pages)
    row["outcome"] = out["kind"]
    state["offers"] = None                              # every turn makes its own offers (change A)
    if out.get("log"):                                  # the model's own explanation: log only, never shown
        row["model_explanation"] = out["log"]
    if out.get("search_miss") or (out.get("plan") or {}).get("search_miss"):
        row["search_miss"] = True
    if (out.get("plan") or {}).get("general_explanation"):   # a word the dictionary does not explain yet
        row["general_explanation"] = True
    if out["kind"] == "about":                          # a question about the last answer or decline (change B)
        return dict(kind="decline", message=out["message"], about=True)
    if out["kind"] == "ready":
        plan = out["plan"]
        result = timed(fetch.fetch, plan, db)
        if result is None:                              # past the time limit: kept, so a narrower follow-up can edit it
            state.setdefault("history", []).append(out["request"])
            state["pending"], state["picker"], state["offers"] = None, None, None
            row.update(outcome="too_slow", request=out["request"])
            return dict(kind="decline", message=fetch.say(db, "too slow", seconds=f"{config.QUERY_SECONDS:g}"))
        page = show.render(plan, result, release(db))
        listed = fetch.shown_schools(plan, result)[:LISTED]   # the schools the answer listed, for "those" (P3)
        page["listed"] = [[u, (fetch.Data(db).names([u]).get(u) or ("",))[0]] for u in listed]
        state.setdefault("history", []).append(out["request"])
        state["pending"], state["picker"], state["last_decline"] = None, None, None
        look = result.get("look_around")                # change C: what the related rows hold, with offers
        if look:
            row["look_around"] = True
            page["message"] = look["message"]
            plan.setdefault("offers", []).extend(look["offers"])
            page["offers"] = (page.get("offers") or []) + [o["label"] for o in look["offers"]]
        extra = result.get("second_majors")             # first and second majors (owner order 2026-12-08)
        if extra:
            plan.setdefault("offers", []).append(extra)
            page["offers"] = (page.get("offers") or []) + [extra["label"]]
        state["offers"] = plan.get("offers") or None    # a button under the answer, such as "Today's schools only"
        if out.get("instead"):
            page["message"] = out["instead"]
        row.update(request=out["request"], rows=len(result["rows"]), interpreted=page.get("interpreted"),
                   had_value=any(isinstance(c, tuple) for r in result["rows"] for c in r))   # a figure, not only labels
    elif out["kind"] == "clarify":
        state["pending"], state["last_decline"] = out["options"], None
        if out.get("request"):                          # kept as the previous request while the question is open
            state.setdefault("history", []).append(out["request"])
        page = dict(kind="clarify", message=out["question"], options=[o["label"] for o in out["options"]])
        row["options"] = [o["request"] for o in out["options"]]
    elif out["kind"] == "picker":
        state["picker"], state["pending"], state["last_decline"] = out, None, None
        state.setdefault("history", []).append(out["request"])  # kept, so "show 2023-24" edits it before a school is picked
        page = dict(kind="picker", name=out["name"], message=f'Which school do you mean by "{out["name"]}"?',
                    candidates=[(c["id"], f"{c['name']} ({c['city']}, {c['state']})") for c in out["candidates"]])
    else:
        page = dict(kind=out["kind"], message=out["message"])
        row.update(detail=out.get("detail"), missing=out.get("missing"))
        if out["kind"] == "decline":
            if out.get("request"):                      # kept, so "show 2023-24" or "why not?" can follow
                state.setdefault("history", []).append(out["request"])
            state["last_decline"] = dict(message=out["message"], missing=out["missing"], pointer=out.get("pointer"),
                                         closest=out.get("closest"), request=out.get("request"))
            state["pending"] = None
            log.decline(dict(conversation=row.get("conversation"), turn=row.get("turn"), question=row.get("question"),
                             wanted=out.get("wanted") or out.get("request"),
                             missing=out["missing"], closest=out.get("closest"), message=out["message"]))
    return page


def error_kind(error):
    """Which friendly message a failed model call gets, from the API's own error type (never the user's words):
    "limit" (the account's usage limit), "access" (the model is not open to this key), "timeout" (past the time limit),
    "down" (the API or the network failed), or None (the reply could not be read: the usual "could not read")."""
    name, _, text = (error or "").partition(":")
    if "usage limit" in text:
        return "limit"
    return {"APITimeoutError": "timeout", "AuthenticationError": "access", "PermissionDeniedError": "access",
            "NotFoundError": "access", "APIConnectionError": "down", "InternalServerError": "down",
            "OverloadedError": "down", "RateLimitError": "down", "ServiceUnavailableError": "down"}.get(name)


def over_limit(state, log):
    """The spending guard (owner decision 2026-11-26): "daily" when today's API spend has reached config.DAILY_USD,
    "conversation" when this conversation has asked config.CONVERSATION_QUESTIONS typed questions; 0 turns a limit off."""
    if config.DAILY_USD and log.spent_today() >= config.DAILY_USD:
        return "daily"
    if config.CONVERSATION_QUESTIONS and state.get("questions", 0) >= config.CONVERSATION_QUESTIONS:
        return "conversation"
    return None


def status(step, db_path=None):
    """The status line's words for a step: finding, reading, searching, getting, writing."""
    return message(f"status {step}", db_path) or step


def message(key, db_path=None):
    """A terms.csv message, for the page (the status line, "stopped")."""
    db = connect(db_path or config.LOCAL_DB.as_posix())
    try:
        return fetch.say(db, key)
    finally:
        db.close()


def ask(question, state, log, db_path=None, call=None, model=None, progress=None):
    """`progress(step)`, if given, is told each step as it starts, for the status line."""
    db_path = db_path or config.LOCAL_DB.as_posix()
    progress = progress or (lambda step: None)
    start = time.time()
    limit = over_limit(state, log)
    if limit:                                           # the spending guard: no model call, logged, a friendly message
        log.question(dict(conversation=state.setdefault("conversation_id", uuid.uuid4().hex[:12]), turn=state.get("turns", 0),
                          question=question, outcome="limit_" + limit))
        return dict(kind="decline", message="", error=limit)
    state["questions"] = state.get("questions", 0) + 1
    question = question.replace("–", "-").replace("—", "-")   # en and em dashes as hyphens ("2014-15"):
    progress("finding")                                                    # a character cleanup, not a wording rule
    turns = (state.get("memory") or [])[-interpret.TURNS_SHOWN:]
    offers = resolve.open_offers(state)
    listed = (turns[-1].get("listed") or []) if turns else []   # the last answer's schools, for "those" (P3)
    carried = [t["request"] for t in turns if t.get("request")] + [o["request"] for o in offers] + \
        ([dict(rq.empty("schools"), schools=[dict(name=n, id=u) for u, n in listed])] if listed else [])   # their items stay
    short = shortlist.shortlist(question, db_path, carried)                                       # on the shortlist
    short_now = {"short": short}

    def searched(words):                            # the model's own search, on the latest shortlist
        progress("searching")
        short_now["short"], added = shortlist.extend(short_now["short"], words, db_path)
        return short_now["short"], added
    progress("reading")
    reply, meta = interpret.interpret(question, short, call=call, model=model, search=searched if config.AI_SEARCH else None,
                                      turns=state.get("memory") or [], offers=offers)
    short = meta.get("short") or short
    log.add_spend(meta["cost_usd"])
    progress("getting")
    db = connect(db_path)
    try:
        out = resolve.resolve(reply, short, state, db, db_path)
        row = dict(**turn(state), question=question, reply=reply, shortlist={t: key for t, (_, key) in short["tags"].items()},
                   raw_reply=meta.get("raw_reply"), prompt_parts=meta.get("prompt_parts"),
                   model=meta["model"], tokens_in=meta["input_tokens"], tokens_out=meta["output_tokens"],
                   cache_write=meta.get("cache_write_tokens"), cache_read=meta.get("cache_read_tokens"),
                   cost_usd=meta["cost_usd"], model_seconds=meta["seconds"], model_error=meta["error"],
                   calls=meta.get("calls"), searches=meta.get("searches"), search_seconds=meta.get("search_seconds"))
        page = finish(out, state, db, log, row)
        checked_say(reply, state, page, row)
        remember(state, question, out, page)
    finally:
        db.close()
    if reply is None and error_kind(meta["error"]):   # the page shows a friendly message for this kind
        page["error"] = row["error_kind"] = error_kind(meta["error"])
    row["seconds"] = round(time.time() - start, 2)
    page["trace"] = trace(db_path, short, row, out, page)
    log.question(row)
    page["seconds"] = row["seconds"]
    return page


def trace(db_path, short, row, out, page):
    """"How I got this answer" (P5, approved in the step 3 proposal, section 4): what the search found, how the
    question was read, the query, and the checks, in plain words with labels only (no table or variable names).
    Wording: terms.csv messages "trace ...". `short` is None for a button, which needs no search."""
    db = connect(db_path)
    try:
        say = lambda key, **k: fetch.say(db, f"trace {key}", **k)
        lines = []
        if short:
            top = [x.get("name") for x in short.get("measures") or []][:3]
            lines.append(say("found", measures=len(short.get("measures") or []), schools=len(short.get("schools") or []),
                             groups=len(short.get("groups") or []), names="; ".join(top)))
        for s in row.get("searches") or []:
            lines.append(say("searched", words=s.get("words") or ""))
        outs = out.get("outcomes") or [out]
        for o in outs:
            plan = o.get("plan") or {}
            request = plan.get("request") or o.get("request")
            if request:
                label = {m["id"]: m.get("name") for m in (short or {}).get("measures") or []}
                label.update({m["id"]: m.get("name") for m in plan.get("measures") or []})
                y = request.get("year") or {}
                lines.append(say("read", operation=rq.OPERATIONS.get(request.get("operation"), request.get("operation") or ""),
                                 what="; ".join(label.get(m["id"]) or say("a figure") for m in request.get("measures") or [])
                                 or say("no figure"),
                                 who="; ".join([s.get("name") or str(s.get("id")) for s in request.get("schools") or []] +
                                               list(request.get("groups") or [])) or say("nation"),
                                 when=y.get("stated") or say("latest"),
                                 schools=request.get("schools_shown") or say("not said"),
                                 years=request.get("years_shown") or say("not said")))
            if plan.get("measures") and o.get("kind") == "ready":
                titles = dict(db.execute('SELECT "table", title FROM dict_year_meaning'))
                periods = "; ".join(dict.fromkeys(m.get("period") or "" for m in plan["measures"]))
                lines.append(say("query", tables="; ".join(dict.fromkeys(titles.get(m.get("period_table"), "")
                                                                        for m in plan["measures"])), periods=periods))
                missing = sorted({str(y) for m in plan["measures"] for y in (m.get("years") or {}).get("missing") or []})
                lines.append(say("years missing", missing=", ".join(missing)) if missing else say("years held"))
        if row.get("rows") is not None:
            lines.append(say("rows", rows=row["rows"]))
        if page.get("kind") == "decline" and not page.get("about") and row.get("outcome") != "too_slow":
            lines.append(say("declined"))
        if row.get("look_around"):
            lines.append(say("look around"))
        if row.get("outcome") == "too_slow":
            lines.append(say("too slow", seconds=f"{config.QUERY_SECONDS:g}"))
        if row.get("say"):
            lines.append(say("say dropped", why=row["say_dropped"]) if row.get("say_dropped") else say("say kept"))
        lines.append(say("time", seconds=row.get("seconds"), model=row.get("model_seconds") or 0))
        return [x for x in lines if x]
    finally:
        db.close()


def summarize(page, state, log, call=None, model=None, on_text=None):
    """The written summary of an answer, or None (no table, the call failed, or a number was not in the table: then
    it is dropped and logged). Every call is logged with its time and cost."""
    text, meta = summary.summarize(page, call=call, model=model, on_text=on_text)
    log.add_spend(meta.get("cost_usd"))
    if meta.get("text") is not None or meta.get("error"):
        log.summary(dict(conversation=state.get("conversation_id"), turn=state.get("turns"), kept=meta["kept"],
                         text=meta.get("text"), missing=meta["missing"], error=meta["error"], model=meta["model"],
                         seconds=meta["seconds"], tokens_in=meta["input_tokens"], tokens_out=meta["output_tokens"],
                         cost_usd=meta["cost_usd"]))
    return text


def run_direct(request, state, log, db_path, question):
    db_path = db_path or config.LOCAL_DB.as_posix()
    start = time.time()
    db = connect(db_path)
    try:
        out = resolve.resolve_request(request, resolve.Dictionary(db, db_path), None)
        row = dict(**turn(state), question=question, reply=None, model=None)
        page = finish(out, state, db, log, row)
        remember(state, question, out, page)
    finally:
        db.close()
    row["seconds"] = round(time.time() - start, 2)
    page["trace"] = trace(db_path, None, row, out, page)
    log.question(row)
    page["seconds"] = row["seconds"]
    return page


def choose(index, state, log, db_path=None):
    option = state["pending"][index]
    state["pending"] = None                             # choosing an option answers the open question
    return run_direct(option["request"], state, log, db_path, question=f"[option] {option['label']}")


def take_offer(index, state, log, db_path=None):
    """A button offered under an answer: runs its request directly, with no model call."""
    offer = state["offers"][index]
    state["offers"] = None
    return run_direct(offer["request"], state, log, db_path, question=f"[offer] {offer['label']}")


def pick_school(unitid, state, log, db_path=None):
    waiting = state["picker"]
    state["picker"] = None                              # picking a school answers the open question
    request = waiting["request"]
    request["schools"][waiting["index"]]["id"] = unitid
    return run_direct(request, state, log, db_path, question=f"[picked school] {unitid}")


def cancel(state):
    """The school picker's Cancel (version 1's button): the request waiting for a school is dropped, so the next
    question starts from the request before it."""
    if state.get("picker"):
        history = state.get("history") or []
        if history and history[-1] is state["picker"]["request"]:
            history.pop()
    state["picker"] = None
