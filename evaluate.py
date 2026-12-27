"""Runs the 25 questions twice (before, after) and writes the evaluation workbook.

    python evaluate.py                       default model through Ollama
    python evaluate.py --retrieval-only      search quality only, no model, 2 seconds

The automatic score is a first pass. Open the workbook, read all 50 answers and type
1 or 0 in the yellow "Your score" column where you disagree: the summary recalculates.
"""
import argparse
import json
import platform
import re
import statistics
import time
from pathlib import Path

import psutil
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from campusmind import chunking, retrieval
from campusmind.assistant import DEFAULT_MODEL, PDF, ROOT, Assistant
from campusmind.llm import ERROR

QUESTIONS = json.loads((ROOT / "data" / "questions.json").read_text(encoding="utf-8"))
RUNS = [("Before", "fixed"), ("After", "course")]
K = 4


def has_all(groups, text):
    """Every required fact must appear in the text."""
    return all(any(re.search(p, text, re.I) for p in group) for group in groups)


def grade(q, r):
    if r["answer"].startswith(ERROR):
        return 0                               # a crash is a miss, never a correct refusal
    if q["type"] == "absent":
        return int(r["refused"])
    # A model that has lost the plot counts "1. 2. 3. 4. ..." and hits any number by luck.
    babble = len(set(re.findall(r"\d+", r["answer"]))) > 10
    return int(not r["refused"] and not babble and has_all(q["accept"], r["answer"]))


def retrieval_scores(strategy):
    index = retrieval.BM25(chunking.load(str(PDF), strategy))
    rows = {}
    for q in QUESTIONS:
        if q["type"] == "absent":
            continue
        right = [p.text for p, _ in index.search(q["question"], K)
                 if set(p.pages) & set(q["pages"])]
        rows[q["id"]] = {"page": bool(right),
                         "evidence": has_all(q.get("evidence", q["accept"]), " ".join(right))}
    return rows, len(index.passages)


def run(model, strategy):
    bot = Assistant(model, strategy, K)
    bot.ask("warm up")                     # so loading time is not counted as answering time
    rows, peak = [], 0
    for q in QUESTIONS:
        r = bot.ask(q["question"])
        peak = max(peak, bot.model.memory_mb())
        r["score"] = grade(q, r)
        rows.append(r)
        print(f"  Q{q['id']:>2} {'ok ' if r['score'] else 'BAD'} {r['seconds']:5.1f}s  "
              f"{r['answer'][:90]!r}")
    return rows, peak


def workbook(model, results, search, path):
    wb = Workbook()
    head, fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="0F5B4A")
    yellow = PatternFill("solid", fgColor="FFF3B0")
    s = wb.active
    s.title = "Summary"

    def style(ws, row, widths):
        for c in ws[row]:
            c.font, c.fill = head, fill
            c.alignment = Alignment(wrap_text=True, vertical="center")
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w

    for label, strategy in RUNS:
        ws = wb.create_sheet(label)
        ws.append(["No.", "Type", "Question", "Correct answer", "Correct page", "Model answer",
                   "Pages shown", "Refused", "Auto score", "Your score", "Final score",
                   "Made up", "Seconds"])
        style(ws, 1, [6, 9, 44, 34, 10, 52, 14, 9, 8, 8, 8, 9, 9])
        for n, (q, r) in enumerate(zip(QUESTIONS, results[label][0]), 2):
            pages = ", ".join("-".join(map(str, x["pages"])) for x in r["sources"])
            ws.append([q["id"], q["type"], q["question"], q["gold"],
                       ", ".join(map(str, q["pages"])) or "none", r["answer"], pages,
                       "error" if r["answer"].startswith(ERROR) else "yes" if r["refused"] else "no",
                       r["score"], None,
                       f'=IF(J{n}="",I{n},J{n})', f'=IF(AND(H{n}="no",K{n}=0),1,0)',
                       round(r["seconds"], 2)])
            ws[f"J{n}"].fill = yellow
            for c in ws[n]:
                c.alignment = Alignment(wrap_text=True, vertical="top")
                if isinstance(c.value, str) and c.value.startswith("=") and c.column not in (11, 12):
                    c.data_type = "s"          # a model answer is never a formula
        ws.freeze_panes = "D2"

    s.append(["Measure", "Before: fixed 180-word windows", "After: course-aware passages"])
    style(s, 1, [46, 30, 30])

    def line(name, f, fmt=None):
        s.append([name] + [f(label) for label, _ in RUNS])
        if fmt:
            for c in s[s.max_row][1:]:
                c.number_format = fmt

    line("Accuracy, all 25", lambda x: f"=SUM({x}!K2:K26)/25", "0%")
    for kind, n in (("easy", 10), ("hard", 10), ("absent", 5)):
        line({"easy": "Easy (10)", "hard": "Hard (10)",
              "absent": "Correctly refused, not in document (5)"}[kind],
             lambda x: f'=SUMIF({x}!B2:B26,"{kind}",{x}!K2:K26)/{n}', "0%")
    line("Made something up (answered, and was wrong)", lambda x: f"=SUM({x}!L2:L26)/25", "0%")
    line("Average response time (s)", lambda x: f"=AVERAGE({x}!M2:M26)", "0.00")
    line("Slowest response (s)", lambda x: f"=MAX({x}!M2:M26)", "0.00")
    line("Peak memory, model + program (MB)", lambda x: round(results[x][1]))
    line("Search: correct page in top 4 (of 20)",
         lambda x: sum(v["page"] for v in search[x][0].values()))
    line("Search: every fact needed was handed to the model (of 20)",
         lambda x: sum(v["evidence"] for v in search[x][0].values()))
    line("Passages in the index", lambda x: search[x][1])
    s.append([])
    for row in ([f"Model: {model}"],
                [f"Machine: {platform.processor() or platform.machine()}, "
                 f"{psutil.virtual_memory().total / 1e9:.0f} GB RAM, {platform.system()}"],
                [f"Run on {time.strftime('%d %b %Y, %H:%M')}. Temperature 0, top {K} passages. "
                 "Only the way the document is cut up changed between the two runs."]):
        s.append(row)
    wb.save(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--retrieval-only", action="store_true")
    a = ap.parse_args()
    search = {label: retrieval_scores(st) for label, st in RUNS}
    for label, st in RUNS:
        rows, n = search[label]
        lost = [i for i, v in rows.items() if not v["evidence"]]
        print(f"{label:6} {st:6} {n} passages | page found "
              f"{sum(v['page'] for v in rows.values())}/20 | every fact retrieved "
              f"{sum(v['evidence'] for v in rows.values())}/20 (missing: {lost})")
    if a.retrieval_only:
        return
    results = {}
    for label, st in RUNS:
        print(f"\n{label} ({st})")
        results[label] = run(a.model, st)
        rows = results[label][0]
        print(f"  auto score {sum(r['score'] for r in rows)}/25, average "
              f"{statistics.mean(r['seconds'] for r in rows):.1f}s")
    out = ROOT / "results" / f"evaluation_{re.sub(r'[^A-Za-z0-9.]+', '_', Path(a.model).name)}.xlsx"
    workbook(a.model, results, search, out)
    print(f"\nSaved {out}\nNow read all 50 answers and correct the yellow column.")


if __name__ == "__main__":
    main()
