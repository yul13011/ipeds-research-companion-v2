"""Step 5 diagnosis "make the data reachable" (owner brief, 2026-12-02; docs/V3_PROPOSAL.md section 4). Diagnosis only.

Level 1 (default, no model call): for each question, is every measure it needs on the shortlist? Each needed measure is
  listed      on the shortlist with a tag the model can use
  variant     folded into a listed near-duplicate ("also by subgroup, not listed: search for one if asked")
  cut         matched by the search but dropped by the shortlist's limits (PER_TABLE, SET_UP)
  no match    shares no word with the question
and whether the breakdown set the question needs (if any) is listed.

Level 2 (--live --yes, one Haiku call per question, about $0.04 in all): the answer, with what the model asked for.
Logs go to logs/step5/; nothing reaches the shared log.
"""
import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config
from path import answer, shortlist
from path.log import Log

NP = "COST2_NETPRICE.NPT4{}2"                   # Harvard is private: the NPT4x2 columns (2023-24)
CASES = [
    # (id, family, question, needed measures, needed breakdown set or None)
    ("A01b", "Net price by income", "Net price by family income at Harvard", [NP.format(i) for i in range(1, 6)], None),
    ("A01r", "Net price by income", "Net price for families earning $30k to $110k at Harvard", [NP.format(i) for i in (2, 3, 4)], None),
    ("A02b", "Race/ethnicity (enrollment)", "Undergraduate enrollment by race and ethnicity at UCLA", ["EFA.EFTOTLT"],
     ("By race and ethnicity", "EFA")),
    ("A02r", "Race/ethnicity (enrollment)", "How many Black and Hispanic undergraduates at UCLA?", ["EFA.EFBKAAT", "EFA.EFHISPT"], None),
    ("A03b", "Race/gender (degrees)", "Bachelor's degrees by race and gender at Spelman",
     [f"C_A.C{r}{g}" for r in ("AIAN", "ASIA", "BKAA", "HISP", "NHPI", "WHIT", "2MOR", "UNKN", "NRAL") for g in "MW"], None),
    ("A03r", "Race/gender (degrees)", "Bachelor's degrees awarded to Hispanic women at UT El Paso", ["C_A.CHISPW"], None),
    ("A04b", "Graduation rates by race/Pell", "Six-year graduation rate by race at the University of Alabama",
     [f"DRVGR.GBA6RT{r}" for r in ("AN", "AS", "NH", "BK", "HS", "WH", "2M", "UN", "NR")], None),
    ("A04r", "Graduation rates by race/Pell", "Graduation rate for Pell and subsidized-loan students at Georgia State",
     ["DRVGR.PGGRRTT", "DRVGR.SSGRRTT"], None),
    ("A05b", "Graduation time", "4-, 6- and 8-year graduation rates at Ohio State", ["GR200.BAGR100", "GR200.BAGR150", "GR200.BAGR200"], None),
    ("A05r", "Graduation time", "Graduation rate within 150% and 200% of normal time at Miami Dade College",
     ["GR200.L4GR150", "GR200.L4GR200"], None),
    ("A06b", "Outcome Measures", "Outcome Measures for all cohorts at Arizona State",
     ["DRVOM.OM_FTFT_AWD8P", "DRVOM.OM_FTNFT_AWD8P", "DRVOM.OM_PTFT_AWD8P", "DRVOM.OM_PTNFT_AWD8P"], None),
    ("A06r", "Outcome Measures", "8-year completion for part-time Pell students at Arizona State", ["DRVOM.OM2PellAwdp8"], None),
    ("A07b", "Cost of attendance", "Cost of attendance by residency and living arrangement at UCLA",
     ["DRVCOST.CINSON", "DRVCOST.COTSON", "DRVCOST.CINSOFF", "DRVCOST.COTSOFF", "DRVCOST.CINSFAM", "DRVCOST.COTSFAM"], None),
    ("A07r", "Cost of attendance", "Out-of-state cost of attendance living off campus at UCLA", ["DRVCOST.COTSOFF"], None),
    ("A08b", "Aid by living arrangement", "Students awarded aid by living arrangement at Purdue",
     ["COST2_FINANCIALAID.GISTON2", "COST2_FINANCIALAID.GISTWF2", "COST2_FINANCIALAID.GISTOF2", "COST2_FINANCIALAID.GISTUN2"], None),
    ("A08r", "Aid by living arrangement", "How many aid recipients live on campus at Purdue?", ["COST2_FINANCIALAID.GISTON2"], None),
    ("A09b", "Finance by function and type", "Expenses by function and type at the University of Michigan",
     [f"F_F1A.F1C{f}1" for f in ("01", "02", "03", "05", "06", "07", "10", "11", "12")] + ["F_F1A.F1C191", "F_F1A.F1C192", "F_F1A.F1C193"], None),
    ("A09r", "Finance by function and type", "Instruction salaries vs research salaries at the University of Michigan",
     ["F_F1A.F1C012", "F_F1A.F1C022"], None),
    ("A10b", "Admissions by gender", "Applicants, admits and enrolled by gender at MIT",
     ["ADM.APPLCNM", "ADM.APPLCNW", "ADM.ADMSSNM", "ADM.ADMSSNW", "ADM.ENRLM", "ADM.ENRLW"], None),
    ("A10r", "Admissions by gender", "How many women were admitted to MIT?", ["ADM.ADMSSNW"], None),
    ("A11b", "SAT/ACT", "SAT and ACT score ranges at Vanderbilt",
     ["ADM.SATVR25", "ADM.SATVR75", "ADM.SATMT25", "ADM.SATMT75", "ADM.ACTCM25", "ADM.ACTCM75"], None),
    ("A11r", "SAT/ACT", "SAT Math 25th and 75th percentile at Vanderbilt", ["ADM.SATMT25", "ADM.SATMT75"], None),
    ("A12b", "Age", "Undergraduates by age group at Western Governors University", ["EFB.EFAGE09"], ("Fall enrollment by age", "EFB")),
    ("A12r", "Age", "Share of undergraduates aged 25 and older at Western Governors University", ["DRVEF.DVEF02"], None),
    ("A13b", "Faculty rank (control)", "Average faculty salary by rank at Penn State",
     ["DRVHR.SalProf", "DRVHR.SalAssc", "DRVHR.SalAsst", "DRVHR.SalInst", "DRVHR.Sallect", "DRVHR.SALNRNK"], None),
    ("A13r", "Faculty rank (control)", "Average salary of full and associate professors at Penn State",
     ["DRVHR.SalProf", "DRVHR.SalAssc"], None),
    ("B1", "Coded answer", "Is Yale test optional?", ["ADM.ADMCON7"], None),
    ("B2", "Coded answer", "How many schools are test optional?", ["ADM.ADMCON7"], None),
    ("B3", "Coded answer", "Which schools make the SAT or ACT optional?", ["ADM.ADMCON7"], None),
]


def level1(db_path):
    index = shortlist.get_index(db_path)
    entries = index["measures"][1]
    out = []
    for cid, family, question, needed, bset in CASES:
        short = shortlist.shortlist(question, db_path)
        listed = {m["id"]: m["tag"] for m in short["measures"]}
        listed_families = {entries[m]["family"]: m for m in listed if m in entries and entries[m].get("family")}
        score = index["measures"][0].scores(shortlist.corrected(question, index["vocabulary"]))
        status = {}
        for mid in needed:
            if mid not in entries:
                status[mid] = "not in dictionary"
            elif mid in listed:
                status[mid] = "listed"
            elif entries[mid].get("family") in listed_families:
                status[mid] = "variant"
            elif score.get(mid, 0) > 0:
                status[mid] = "cut"
            else:
                status[mid] = "no match"
        sets = [s for s in short["sets"] if bset and (s["set"], s["table"]) == bset]
        tables = sorted({m["table"] for m in short["measures"] if m.get("table")})
        out.append(dict(id=cid, family=family, question=question, status=status, set_needed=bset, set_listed=bool(sets),
                        n_measures=len(short["measures"]), tables=tables))
    return out


def live_one(case, model, folder):
    cid, family, question, needed, bset = case
    sub = Path(folder) / cid
    sub.mkdir(parents=True, exist_ok=True)
    page = answer.ask(question, {}, Log(sub), model=model)
    row = json.loads((sub / "questions.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    pages = page.get("pages") or [page]
    request = row.get("request") or ((row.get("reply") or {}).get("request")) or {}
    got = sorted({m["id"] for m in request.get("measures") or []} |
                 {m["id"] for p in row.get("parts") or [] for m in (p.get("request") or {}).get("measures") or []})
    return dict(id=cid, question=question, kind=page["kind"], outcome=row.get("outcome"),
                interpreted=" | ".join(p.get("interpreted") or "" for p in pages if p.get("interpreted")),
                message=" | ".join(p.get("message") or "" for p in pages if p.get("message"))[:300],
                say=page.get("say"), measures=got, breakdown=request.get("breakdown"), operation=request.get("operation"),
                needed_got=sorted(set(needed) & set(got)), needed_missing=sorted(set(needed) - set(got)),
                columns=[p.get("table", {}).get("columns") for p in pages if p.get("table")],
                searches=[s.get("words") for s in row.get("searches") or []], trace=page.get("trace"),
                cost=row.get("cost_usd"), seconds=row.get("seconds"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="also run each question once on the model (costs money)")
    parser.add_argument("--yes", action="store_true")
    parser.add_argument("--model", default="haiku")
    parser.add_argument("--only", nargs="*", help="case ids")
    parser.add_argument("--workers", type=int, default=4)
    a = parser.parse_args()
    db_path = config.LOCAL_DB.as_posix()
    folder = ROOT / "logs" / "step5"
    folder.mkdir(parents=True, exist_ok=True)
    global CASES
    if a.only:
        CASES = [c for c in CASES if c[0] in a.only]
    one = level1(db_path)
    (folder / "level1.json").write_text(json.dumps(one, indent=1), encoding="utf-8")
    for r in one:
        counts = {k: sum(v == k for v in r["status"].values()) for k in ("listed", "variant", "cut", "no match", "not in dictionary")}
        print(r["id"], {k: v for k, v in counts.items() if v}, "set listed" if r["set_listed"] else ("SET MISSING" if r["set_needed"] else ""))
    if not a.live:
        return
    if not a.yes:
        sys.exit("--live costs money: add --yes")
    model = {k.lower(): v for k, v in config.MODELS.items()}.get(a.model.lower(), a.model)
    began = time.time()
    with ThreadPoolExecutor(a.workers) as pool:
        two = list(pool.map(lambda c: live_one(c, model, folder / "live"), CASES))
    (folder / "level2.json").write_text(json.dumps(two, indent=1, default=str), encoding="utf-8")
    for r in two:
        print(r["id"], r["kind"], r["outcome"], "missing:", len(r["needed_missing"]), "searched:", r["searches"])
    print(f"cost ${sum(r['cost'] or 0 for r in two):.4f}, {time.time() - began:.0f} s")


if __name__ == "__main__":
    main()
