# CampusMind

Ask a question about a university syllabus and get an answer with the page it came from.
Everything runs on your own laptop: no cloud model, no API key, no data sent out.

The document is Anna University's B.Tech Artificial Intelligence and Data Science
curriculum and syllabus, Regulations 2017 (105 pages), included in `data/`.

## Run it (about 5 minutes, plus a 986 MB model download)

1. Install [Python 3.10+](https://www.python.org/downloads/) and [Ollama](https://ollama.com/download). Open Ollama once.
2. In this folder:

```
ollama pull qwen2.5:1.5b
pip install -r requirements.txt
python app.py
```

3. Open http://127.0.0.1:8000. You can turn Wi-Fi off now.

Prefer the terminal? `python ask.py "Which page replacement algorithms must students implement?"`

Another model under 4 billion parameters: add `--model llama3.2:3b` to any command.

## How it works

1. **Cut** (`campusmind/chunking.py`): the PDF is split at course and unit headings. The course
   name is written on every passage, and each passage remembers its pages.
2. **Search** (`campusmind/retrieval.py`): BM25 keyword search picks the 4 best passages.
3. **Answer** (`campusmind/llm.py`): Qwen2.5-1.5B (1.54 billion parameters, Apache 2.0) reads only
   those passages and must reply NOT IN DOCUMENT when the answer is missing.
4. **Show**: the page numbers and passages appear under every answer.

## Test it

```
python evaluate.py                    # 25 questions, twice, writes results/*.xlsx
python evaluate.py --retrieval-only   # search quality only, no model needed
```

The 25 questions are in `data/questions.json`: 10 easy, 10 hard, 5 with no answer in the document.

One thing changed between the two runs: how the document is cut.

| Qwen2.5-1.5B, 25 questions | Before: fixed 180-word windows | After: course-aware passages |
|---|---|---|
| Correct answers | 16 (64%) | 18 (72%) |
| Easy, out of 10 | 8 | 9 |
| Hard, out of 10 | 3 | 4 |
| No answer in the document, correctly refused, out of 5 | 5 | 5 |
| Made something up | 9 (36%) | 6 (24%) |
| Search: correct page among the 4 passages, out of 20 | 19 | 20 |
| Search: every fact needed reached the model, out of 20 | 17 | 18 |

Response time, memory and all 50 answers are in the workbook in `results/`. With 25 questions,
a gain of two is encouraging, not proof.

## Three worst failures (after the change)

1. **Names the wrong system for Embedded Systems, Unit V (Q18).** The PDF prints this one course code
   with a space, "AD 8005", so the splitter missed it and labelled the whole course Parallel
   Computing. The model then listed topics instead of MICRO C/OS-II. Next fix: accept the space.
   It is left unfixed here because repairing code to pass its own test would flatter the score.
2. **Says Rs. 4 per unit; the answer is Rs. 6 (Q13).** The right passage was found, but the domestic
   and commercial tariffs look alike and the model read the domestic row. Next fix: write the table
   heading on every row.
3. **Says Semester VIII carries 183 credits (Q16).** 183 is the whole programme. Comparing two
   semesters needs two searches and a subtraction. Next fix: search for each part separately and do
   the arithmetic in code.

The change also broke an easy question: Engineering Graphics carries 4 credits, and the model now says
2, reading the wrong column of the "L T P C" line.

## Known limits

- Keyword search misses paraphrases that share no words with the syllabus.
- Small models are weak at arithmetic across tables.
- The automatic score looks for required facts. A person must read the answers and correct it.

## Universities

`universities/university_scores.xlsx` ranks 25 private universities for an AI enabled campus, using
their NIRF 2025 filings. Weights are editable. Rebuild it with `python universities/score.py`.
