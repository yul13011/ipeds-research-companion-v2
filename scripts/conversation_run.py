"""Part A step 2: run the conversation test set (docs/evaluation/questions.csv, source "conversation") through the live path.

    .venv\\Scripts\\python.exe scripts/conversation_run.py --yes --model haiku              # 4 workers
    .venv\\Scripts\\python.exe scripts/conversation_run.py --yes --model sonnet --name sonnet_base
    .venv\\Scripts\\python.exe scripts/conversation_run.py --yes --model haiku --split test   # held-back third only
    .venv\\Scripts\\python.exe scripts/conversation_run.py --yes --model haiku --name haiku_new --source finance coverage manual
    .venv\\Scripts\\python.exe scripts/conversation_run.py --yes --model haiku --source conversation   # the 31 alone

Each conversation runs in order with its history, as on the page; conversations run side by side. Each turn's
full page (every table row), its requests, time and cost go to logs/conversations/<name>/turns.jsonl; the app's own
question, decline and summary logs go to the same folder. Grade with scripts/conversation_grade.py <name>.
"""
import argparse
import csv
import json
import shutil
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import config
from path import answer, interpret
from path import summary as summary_step
from path.log import Log
import evaluation
from stage4_run import FILES, merge, patient



def conversations(split=None, sources=None):
    by = {}
    for r in evaluation.conversations(include_new=bool(sources)):   # new rows run when their source is named
        if split in (None, r["split"]) and (not sources or r["source"] in sources):
            by.setdefault(r["conv"], []).append((int(r["turn"]), r["question"]))
    return [(conv, sorted(turns)) for conv, turns in by.items()]


def lines(path):
    return path.read_text(encoding="utf-8").splitlines() if path.exists() else []


def run_conversation(job):
    index, conv, turns, folder, model = job
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    log, state = Log(folder), {}
    with open(folder / "turns.jsonl", "a", encoding="utf-8") as out:
        for turn, question in turns:
            n, waits, start = len(lines(folder / "questions.jsonl")), [], time.time()
            summaries = len(lines(folder / "summaries.jsonl"))
            try:
                page = answer.ask(question, state, log, model=model, call=patient(interpret.call_api, waits))
                for part in page.get("pages") or [page]:
                    if config.SUMMARY and part.get("kind") == "answer":
                        part["summary"] = answer.summarize(part, state, log, model=model, call=patient(summary_step.call_api, waits))
                error = None
            except Exception as e:                       # recorded, and the run goes on
                page, error = dict(kind="error", message=repr(e)), repr(e)
            rows = [json.loads(x) for x in lines(folder / "questions.jsonl")[n:]]
            spent = [json.loads(x).get("cost_usd") or 0 for x in lines(folder / "summaries.jsonl")[summaries:]]
            first = rows[0] if rows else {}
            rec = dict(conv=conv, turn=turn, question=question, error=error, seconds=round(time.time() - start, 2), page=page,
                       requests=[q for r in rows for q in ([r.get("request")] + [p.get("request") for p in r.get("parts") or []]) if q],
                       options=first.get("options"), model=first.get("model"), model_seconds=first.get("model_seconds"),
                       tokens_in=first.get("tokens_in"), tokens_out=first.get("tokens_out"),
                       cost_usd=round((first.get("cost_usd") or 0) + sum(spent), 6), rate_waits=waits,
                       say=first.get("say"), say_dropped=first.get("say_dropped"))   # change B: the reply, kept or not
            out.write(json.dumps(rec, default=str) + "\n")
            out.flush()
            print(f"{conv}.{turn} {page['kind']:<9} {rec['seconds']:>5}s  {question[:70]}", flush=True)
    return index


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--yes", action="store_true")
    parser.add_argument("--model", choices=[m.lower() for m in config.MODELS], required=True)
    parser.add_argument("--name", help="run folder under logs/conversations (default: the model)")
    parser.add_argument("--split", choices=("dev", "test"), help="only this part of the set")
    parser.add_argument("--source", nargs="+", choices=evaluation.CONVERSATION_STYLE,
                        help="only these sources, e.g. --source finance coverage manual for the new rows' own baseline")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if not args.yes:
        sys.exit("This makes live API calls. Add --yes to run it.")
    model = config.MODELS[args.model.title()]
    folder = config.LOG_DIR / "conversations" / (args.name or args.model)
    folder.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        (folder / name).unlink(missing_ok=True)
    shutil.rmtree(folder / "parts", ignore_errors=True)
    jobs = [(i, conv, turns, str(folder / "parts" / f"{i:04d}"), model) for i, (conv, turns) in enumerate(conversations(args.split, args.source))]
    start = time.time()
    if args.workers <= 1:
        for job in jobs:
            run_conversation(job)
    else:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(run_conversation, jobs))
    merge([Path(j[3]) for j in jobs], folder)
    print(f"done: {len(jobs)} conversations in {time.time() - start:.0f} s -> {folder}")


if __name__ == "__main__":                              # the workers import this file: only the main process runs
    main()
