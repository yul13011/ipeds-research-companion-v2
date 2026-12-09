"""Local logs: one line per question, and one line per decline. Never the version 1 Google Sheet.

Each line is one JSON object, so the logs open in R with jsonlite::stream_in() or in Python with pandas.
Tests pass their own folder, so they never write to the shared log. The day's API spend is kept beside the logs
(spend.json), for the spending guard.

On the host, each question is also added as one row to version 2's Google Sheet (owner decision 2026-11-27), when both
sheet values are set in config.py. Only the app's own log (no folder given) writes to the sheet, so tests and question-set
runs never do. Adapted from version 1's question_log.py (agent-redesign/prototype/question_log.py, read only): the
write runs on a background thread and a failure is only noted, so the answer always shows and the disk log keeps the
turn.

P5 (owner decisions 2026-12-02): each row carries a short question id and who asked ("owner" or "user"), from the page
(`context`). The sheet's columns are matched by name: columns it lacks are added at the far right, and no filled cell
is changed (the owner's own "who" column is used where it is). Feedback goes to its own tab, "feedback".
"""
import datetime
import json
import logging
import threading
import time
from pathlib import Path
from zoneinfo import ZoneInfo

import config

_SPEND = threading.Lock()                               # several visitors share one process
COLUMNS = ("time", "conversation", "turn", "question", "outcome", "decline_reason", "operation", "measures",
           "schools_or_group", "model", "seconds", "cost_usd",
           "interpreted_as", "n_rows", "had_value", "app_version")   # added 2026-11-27, after the first twelve
QUESTION_COLUMNS = COLUMNS + ("who", "question_id")     # P5: "who" is the owner's column, already in the sheet
FEEDBACK_COLUMNS = ("time", "question_id", "who", "question", "interpreted_as", "rating", "comment", "app_version")
_SHEET = dict(lock=threading.Lock(), tabs={})
_note = logging.getLogger("question_sheet")


class Log:
    def __init__(self, folder=None, context=None, stop=None):
        """`context`: added to every line (question_id, who). `stop`: the page's Stop event; a question logged after
        it was set is logged as "stopped" (owner decision 9.8: the model call finishes and its result is dropped)."""
        self.folder = Path(folder or config.LOG_DIR)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.to_sheet = folder is None and bool(config.QUESTIONS_SHEET and config.SHEET_CREDENTIALS)
        self.context, self.stop = dict(context or {}), stop

    def write(self, name, row):
        row = dict(time=time.strftime("%Y-%m-%dT%H:%M:%S"), **{**self.context, **row})
        with open(self.folder / name, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, default=str) + "\n")

    def question(self, row):
        row = {**self.context, **row}
        if self.stop is not None and self.stop.is_set():
            row.update(outcome="stopped", outcome_before_stop=row.get("outcome"))
        self.write("questions.jsonl", row)
        if self.to_sheet:
            to_sheet(sheet_values(row))

    def feedback(self, row):
        """A thumbs rating, a comment, or feedback about the app (P5). No name or email is asked."""
        row = {**self.context, **row}
        self.write("feedback.jsonl", row)
        if self.to_sheet:
            to_sheet(feedback_values(row), config.FEEDBACK_TAB, FEEDBACK_COLUMNS)

    def feedback_update(self, question_id, **fields):
        """A change to a rating already saved, such as its comment or the other thumb: the same record, never a second
        one (owner order 2026-12-09). The disk log adds a line marked `update`; the sheet changes that row's cells."""
        row = {**self.context, "question_id": question_id, "update": True, **fields}
        self.write("feedback.jsonl", row)
        if self.to_sheet:
            sheet_update(question_id, fields, feedback_values(row), config.FEEDBACK_TAB, FEEDBACK_COLUMNS)

    def decline(self, row):
        self.write("declines.jsonl", row)

    def summary(self, row):
        self.write("summaries.jsonl", row)

    def spent_today(self):
        """US$ of model calls today (Eastern time)."""
        day = datetime.datetime.now(ZoneInfo(config.DAY_ZONE)).date().isoformat()
        try:
            kept = json.loads((self.folder / "spend.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            kept = {}
        return kept.get("usd", 0.0) if kept.get("day") == day else 0.0

    def add_spend(self, usd):
        if not usd:
            return
        with _SPEND:
            day = datetime.datetime.now(ZoneInfo(config.DAY_ZONE)).date().isoformat()
            total = self.spent_today() + usd
            (self.folder / "spend.json").write_text(json.dumps(dict(day=day, usd=round(total, 6))), encoding="utf-8")


def sheet_row(row):
    """One turn's log line as the sheet's columns. The request's parts come from the resolved request (or each part's,
    when several were answered together)."""
    requests = [row["request"]] if row.get("request") else [p["request"] for p in row.get("parts") or [] if p.get("request")]
    answers = [row] if row.get("request") else [p for p in row.get("parts") or [] if p.get("request")]
    counted = [a["rows"] for a in answers if a.get("rows") is not None]
    def each(get):
        return "; ".join(dict.fromkeys(x for r in requests for x in get(r)))
    scope = lambda r: list(r.get("groups") or []) + [s.get("name") or str(s.get("id")) for s in r.get("schools") or []] +         [f"+{u}" for u in r.get("plus_schools") or []] + ([f"peers of {r['peers_of']}"] if r.get("peers_of") else [])
    values = dict(time=now(),
                  conversation=row.get("conversation"), turn=row.get("turn"), question=row.get("question"),
                  outcome=row.get("outcome"), decline_reason=row.get("missing") or row.get("detail") or row.get("error_kind"),
                  operation=each(lambda r: [r.get("operation") or ""]), measures=each(lambda r: [m["id"] for m in r.get("measures") or []]),
                  schools_or_group=each(scope), model=row.get("model"), seconds=row.get("seconds"), cost_usd=row.get("cost_usd"),
                  interpreted_as=" | ".join(a["interpreted"] for a in answers if a.get("interpreted")),
                  n_rows=sum(counted) if counted else None,
                  had_value=any(bool(a.get("had_value")) for a in answers) if counted else None,
                  app_version=config.APP_VERSION)
    return ["" if values[c] is None else values[c] for c in COLUMNS]


def now():
    return datetime.datetime.now(ZoneInfo(config.DAY_ZONE)).strftime("%Y-%m-%d %H:%M:%S")


def sheet_values(row):
    """The question row by column name, with who asked and the question id (P5)."""
    return dict(zip(COLUMNS, sheet_row(row)), who=row.get("who") or "", question_id=row.get("question_id") or "")


def feedback_values(row):
    return dict(time=now(), question_id=row.get("question_id") or "", who=row.get("who") or "",
                question=row.get("question") or "", interpreted_as=row.get("interpreted_as") or "",
                rating=row.get("rating") or "", comment=row.get("comment") or "", app_version=config.APP_VERSION)


def extended(first, wanted):
    """The header after adding, at the far right, the wanted columns it lacks; and how many cells it already had.
    Existing cells are never changed. A first row that isn't version 2's (another first column) is refused."""
    first = list(first)
    while first and not first[-1]:
        first.pop()
    if not first:
        return list(wanted), 0
    if first[0] != wanted[0] or (wanted[1] == "conversation" and first[1:2] != ["conversation"]):
        raise RuntimeError("the sheet's first row is not version 2's header; nothing is written over it")
    return first + [c for c in wanted if c not in first], len(first)


def column_letter(n):
    letters = ""
    while n:
        n, r = divmod(n - 1, 26)
        letters = chr(65 + r) + letters
    return letters


def open_sheet(tab=None, wanted=QUESTION_COLUMNS):
    """A tab of version 2's sheet and its header, opened once (network); the tab is made if it doesn't exist."""
    tab = tab or config.SHEET_TAB
    if tab not in _SHEET["tabs"]:
        import gspread
        client = gspread.service_account_from_dict(json.loads(config.SHEET_CREDENTIALS))
        ref = config.QUESTIONS_SHEET
        book = client.open_by_url(ref) if "://" in ref else client.open_by_key(ref)
        try:
            ws = book.worksheet(tab)
        except gspread.WorksheetNotFound:
            ws = book.add_worksheet(title=tab, rows=1000, cols=len(wanted))
        header, kept = extended(ws.row_values(1), wanted)
        if len(header) > kept:                          # only the new header cells are written
            if ws.col_count < len(header):
                ws.add_cols(len(header) - ws.col_count)
            ws.update(range_name=f"{column_letter(kept + 1)}1", values=[header[kept:]])
        _SHEET["tabs"][tab] = (ws, header)
    return _SHEET["tabs"][tab]


def to_sheet(values, tab=None, wanted=QUESTION_COLUMNS):
    """Add one row on a background thread, each value under its column's name. A failure is noted in the host's log
    only; the disk log already has the row."""
    def add():
        try:
            with _SHEET["lock"]:
                ws, header = open_sheet(tab, wanted)
                ws.append_row(["" if values.get(c) is None else values[c] for c in header], value_input_option="RAW",
                              table_range="A1")
        except Exception:
            _note.exception("question sheet: the row was not written (it is in the disk log)")
    thread = threading.Thread(target=add, daemon=True)
    thread.start()
    return thread


def sheet_update(question_id, fields, fallback, tab, wanted):
    """Change the cells of the question's latest row, on a background thread; a row not found (its write failed) is
    added whole instead. A failure is noted in the host's log only; the disk log already has the change."""
    def change():
        try:
            with _SHEET["lock"]:
                ws, header = open_sheet(tab, wanted)
                ids = ws.col_values(header.index("question_id") + 1)
                rows = [i + 1 for i, v in enumerate(ids) if i and v == question_id]
                if not rows:
                    ws.append_row(["" if fallback.get(c) is None else fallback[c] for c in header], value_input_option="RAW",
                                  table_range="A1")
                    return
                for name, value in fields.items():
                    ws.update_cell(rows[-1], header.index(name) + 1, value)
        except Exception:
            _note.exception("question sheet: the change was not written (it is in the disk log)")
    thread = threading.Thread(target=change, daemon=True)
    thread.start()
    return thread
