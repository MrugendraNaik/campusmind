"""Builds university_scores.xlsx from data.csv. Every score in the workbook is a live formula.

    python universities/score.py
"""
import csv
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as L

HERE = Path(__file__).parent
MIN_GRADUATES = 500
# name, weight, value that scores 0, value that scores 1, why it is here
FEATURES = [
    ("Outcome gap", 30, 0, 0.35,
     "Share of 2023-24 four-year graduates neither placed nor in higher studies. This is the "
     "problem that AI interviews and job preparation are sold to solve, so it weighs most."),
    ("Scale", 25, 0, 20000,
     "Students now in four-year degrees. AI exams and labs cost about the same to set up for "
     "3,000 students or 15,000, so the case gets stronger with size."),
    ("Salary headroom", 15, 1000000, 400000,
     "Median salary of placed four-year graduates, reversed. A lower median leaves more room "
     "for a visible improvement the university can advertise."),
    ("Growth", 15, 0, 1,
     "Rise in approved four-year seats, 2020-21 to 2023-24. Fast growth stretches faculty and "
     "exam staff, which is when automation gets approved."),
    ("Institutional strength", 15, 45, 65,
     "NIRF 2025 score. A proxy for budget and for the ability to run a campus-wide change."),
]
WHY = [
    ("Amrita Vishwa Vidyapeetham",
     "The only one strong on every count. 15,896 four-year students, approved seats doubled from "
     "2,400 to 4,806 in three years, and 707 of 2,843 graduates (25%) neither placed nor in "
     "higher studies. Rank 8, so a win here is a reference other universities notice.",
     "Pilot AI interviews and job preparation with the final-year batch; the 25% is the number to move."),
    ("Amity University",
     "The widest gap at this size: 1,026 of 2,542 graduates (40%) are in neither group, and the "
     "median salary is Rs 5.0 lakh. Placements fell from 1,621 to 1,167 in two years while the "
     "graduating batch barely changed.",
     "Open with the two-year placement trend, then offer a measured pilot in one school."),
    ("Symbiosis International",
     "330 of 815 graduates (40%) are in neither group, and approved four-year seats rose from 930 "
     "to 2,986. Caution: three-year seats fell from 2,046 to 230 in the same period, so much of that "
     "growth looks like courses converting to four years.",
     "The fourth year is new for many courses here. Offer AI and data science content to fill it."),
    ("Sharda University",
     "Approved four-year seats doubled from 1,502 to 3,030, 221 of 806 graduates (27%) are in "
     "neither group, and the median salary is Rs 4.6 lakh. A much larger batch is about to reach "
     "placement season.",
     "Sell readiness: have AI interviews running before the bigger batch graduates."),
    ("Maharishi Markandeshwar",
     "322 of 786 graduates (41%) are in neither group, with the lowest median salary of the 31 "
     "scored, Rs 3.36 lakh. It is smaller, with 4,846 four-year students, so the deal is smaller too.",
     "Best fit for the full campus package, since the outcome problem is broad."),
]


def score_rows(rows, weights=None):
    weights = weights or [f[1] for f in FEATURES]
    out = []
    for r in rows:
        g = int(r["graduates"])
        raw = [(g - int(r["placed"]) - int(r["higher_studies"])) / g, int(r["ug4_students"]),
               int(r["median_salary"]), int(r["seats_2023"]) / int(r["seats_2020"]) - 1,
               float(r["nirf_score"])]
        s = sum(w * max(0, min(1, (v - lo) / (hi - lo)))
                for w, v, (_, _, lo, hi, _) in zip(weights, raw, FEATURES))
        out.append((s / sum(weights) * 100, r))
    return sorted(out, key=lambda x: -x[0])


def main():
    allrows = list(csv.DictReader(open(HERE / "data.csv", encoding="utf-8")))
    rows = [r for _, r in score_rows([r for r in allrows if int(r["graduates"]) >= MIN_GRADUATES])]
    dropped = [r for r in allrows if int(r["graduates"]) < MIN_GRADUATES]
    n, last = len(rows), len(rows) + 1
    base, head = Font(name="Arial", size=10), Font(name="Arial", size=10, bold=True, color="FFFFFF")
    blue, fill = Font(name="Arial", size=10, color="0000FF"), PatternFill("solid", fgColor="0F5B4A")
    wb = Workbook()

    def sheet(title, header, widths, first=False):
        ws = wb.active if first else wb.create_sheet()
        ws.title = title
        ws.append(header)
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[L(i)].width = w
        return ws

    top = sheet("Top 25", ["Rank", "University", "City", "State", "Score / 100",
                           "Strongest reason", "Graduates in neither group", "Outcome gap",
                           "Four-year students", "Median salary (Rs)", "NIRF 2025 rank"],
                [7, 50, 20, 17, 11, 22, 14, 11, 13, 14, 11], True)
    why = sheet("Why the top five", ["Rank", "University", "Why it is here", "How I would open"],
                [7, 32, 80, 55])
    feat = sheet("Features", ["Feature", "Weight", "Scores 0 at", "Scores full marks at",
                              "Why it is scored"], [24, 9, 13, 20, 95])
    sc = sheet("Scores", ["University"] + [f[0] for f in FEATURES] + ["Total", "Rank"],
               [52, 13, 11, 15, 11, 20, 9, 8])
    d = sheet("Data", ["University", "City", "State", "NIRF 2025 rank", "NIRF 2025 score",
                       "Four-year students", "Graduates 2023-24", "Placed", "Higher studies",
                       "Median salary (Rs)", "Approved seats 2020-21", "Approved seats 2023-24",
                       "Outcome gap", "Seat growth", "Source"],
              [52, 20, 17, 10, 10, 12, 12, 9, 10, 13, 12, 12, 10, 10, 78])

    for f in FEATURES:
        feat.append(list(f))
    feat.append(["Total", f"=SUM(B2:B{len(FEATURES) + 1})"])
    notes = ["Blue cells are my judgement. Change a weight and every sheet re-ranks.",
             "Pool: private and private deemed universities in the NIRF 2025 university top 100 that "
             "teach engineering. Mainly medical universities were left out. This misses good "
             "prospects ranked below 100, which is the first thing I would add.",
             f"Universities with under {MIN_GRADUATES} four-year graduates were left out because one "
             "small batch swings the rate: " + ", ".join(r["name"] for r in dropped) + ".",
             "All figures were filed by the universities themselves for NIRF 2025 and cover every "
             "four-year degree, not only engineering.",
             "Neither placed nor in higher studies does not mean unemployed. It includes family "
             "business, exam preparation and people who did not report.",
             "Thapar's filing prints its 2023-24 median as 100000 (Ten Lakh). I used Rs 10,00,000.",
             "Not scored because I could not check it for every university: existing AI vendors, "
             "current AI labs, and who signs."]
    for t in notes:
        feat.append([t])

    for i, r in enumerate(rows, 2):
        num = [int(r[k]) for k in ("ug4_students", "graduates", "placed", "higher_studies",
                                   "median_salary", "seats_2020", "seats_2023")]
        d.append([r["name"], r["city"], r["state"], int(r["rank"]), float(r["nirf_score"]), *num,
                  f"=(G{i}-H{i}-I{i})/G{i}", f"=L{i}/K{i}-1",
                  f"https://www.nirfindia.org/nirfpdfcdn/2025/pdf/University/{r['nirf_id']}.pdf"])
        cells = ["M", "F", "J", "N", "E"]
        sc.append([f"=Data!A{i}"] + [
            f"=Features!$B${k}*MAX(0,MIN(1,(Data!{c}{i}-Features!$C${k})/(Features!$D${k}-Features!$C${k})))"
            for k, c in enumerate(cells, 2)] + [f"=SUM(B{i}:F{i})", f"=RANK(G{i},G$2:G${last})"])

    for k in range(1, 26):
        m = f"MATCH(A{k + 1},Scores!$H$2:$H${last},0)"
        pick = lambda s, c: f"=INDEX({s}!${c}$2:${c}${last},{m})"
        row = f"INDEX(Scores!$B$2:$F${last},{m},0)"
        top.append([k, pick("Data", "A"), pick("Data", "B"), pick("Data", "C"), pick("Scores", "G"),
                    f"=INDEX(Scores!$B$1:$F$1,MATCH(MAX({row}),{row},0))",
                    f"=ROUND(H{k + 1}*INDEX(Data!$G$2:$G${last},{m}),0)",
                    pick("Data", "M"), pick("Data", "F"), pick("Data", "J"), pick("Data", "D")])

    assert [w[0] for w in WHY] == [r["name"] for r in rows[:5]], "the top five changed: rewrite WHY"
    for k, w in enumerate(WHY, 1):
        why.append([k, *w])
    why.append([])
    why.append([None, "Does the order hold?"])
    base_w = [f[1] for f in FEATURES]
    tests = [("All five features weighted equally", [1] * 5)]
    for j, f in enumerate(FEATURES):
        w = list(base_w)
        w[j] = 0
        tests.append((f"{f[0]} removed", w))
    for name, w in tests:
        names = [r["name"] for _, r in score_rows(rows, w)[:5]]
        kept = len(set(names) & {x[0] for x in WHY})
        why.append([None, name, f"{kept} of my five stay in the top five: " + ", ".join(names)])
        print(f"{name}: {kept}/5 {names}")

    for ws in wb:
        for row in ws.iter_rows():
            for c in row:
                c.font = base
                c.alignment = Alignment(vertical="top", wrap_text=ws.title in
                                        ("Why the top five", "Top 25") or c.row == 1 or
                                        (ws is feat and c.column == 5))
        for c in ws[1]:
            c.font, c.fill = head, fill
        ws.freeze_panes = "C2" if ws is top else "B2"
    for row in feat.iter_rows(min_row=2, max_row=6, min_col=2, max_col=4):
        for c in row:
            c.font, c.number_format = blue, "#,##0"
    feat["D2"].number_format = "0%"
    feat["D5"].number_format = "0%"
    first = len(FEATURES) + 3
    for r in range(first, first + len(notes)):
        feat.merge_cells(start_row=r, start_column=1, end_row=r, end_column=5)
        feat.cell(r, 1).alignment = Alignment(wrap_text=True, vertical="top")
        feat.row_dimensions[r].height = 30
    why.cell(8, 2).font = Font(name="Arial", size=10, bold=True)
    formats = {top: {"E": "0.0", "G": "#,##0", "H": "0%", "I": "#,##0", "J": "#,##0"},
               sc: {c: "0.0" for c in "BCDEFG"},
               d: {**{c: "#,##0" for c in "FGHIJKL"}, "E": "0.00", "M": "0%", "N": "0%"}}
    for ws, cols in formats.items():
        for col, fmt in cols.items():
            for c in ws[col][1:]:
                c.number_format = fmt
    wb.save(HERE / "university_scores.xlsx")
    print(f"{n} scored, {len(dropped)} left out for small batches")


if __name__ == "__main__":
    main()
