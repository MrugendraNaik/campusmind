# CampusMind

Ask a question about a university syllabus and get an answer with the page it came from.
Everything runs on your own laptop: no cloud model, no API key, no data sent out.

The document is Anna University's B.Tech Artificial Intelligence and Data Science
curriculum and syllabus, Regulations 2017 (105 pages), included in `data/`.

## Run it (about 5 minutes, plus a 2 GB model download)

1. Install [Python 3.10+](https://www.python.org/downloads/) and [Ollama](https://ollama.com/download). Open Ollama once.
2. In this folder:

```
ollama pull llama3.2:3b
pip install -r requirements.txt
python app.py
```

3. Open http://127.0.0.1:8000. You can turn Wi-Fi off now.

Prefer the terminal? `python ask.py "Which page replacement algorithms must students implement?"`

Short of memory? `ollama pull qwen2.5:1.5b`, then add `--model qwen2.5:1.5b` to any command. It uses
about half the memory and scored one answer lower, but made up more answers.

## How it works

1. **Cut** (`campusmind/chunking.py`): the PDF is split at course and unit headings. The course
   name is written on every passage, and each passage remembers its pages.
2. **Search** (`campusmind/retrieval.py`): BM25 keyword search picks the 4 best passages.
3. **Answer** (`campusmind/llm.py`): Llama 3.2 3B (3.2 billion parameters, Llama 3.2 Community License) reads
   only those passages and must reply NOT IN DOCUMENT when the answer is missing.
4. **Show**: the page numbers and passages appear under every answer.

## Test it

```
python evaluate.py                    # 25 questions, twice, writes results/*.xlsx
python evaluate.py --retrieval-only   # search quality only, no model needed
```

The 25 questions are in `data/questions.json`: 10 easy, 10 hard, 5 with no answer in the document.

One thing changed between the two runs: how the document is cut.

| 25 questions | Llama 3.2 3B, before | Llama 3.2 3B, after | Qwen2.5 1.5B, before | Qwen2.5 1.5B, after |
|---|---|---|---|---|
| Correct answers | 15 (60%) | **19 (76%)** | 16 (64%) | 18 (72%) |
| Easy, out of 10 | 8 | 7 | 8 | 9 |
| Hard, out of 10 | 2 | 7 | 3 | 4 |
| No answer in the document, correctly refused, out of 5 | 5 | 5 | 5 | 5 |
| Made something up | 4 (16%) | **1 (4%)** | 9 (36%) | 6 (24%) |
| Average response time | 0.14 s | 0.11 s | 0.09 s | 0.22 s |
| Peak memory | 2.6 GB | 2.6 GB | 1.2 GB | 1.2 GB |

Before: fixed 180-word windows. After: course-aware passages. Times are from a desktop PC with an
RTX 4090; a laptop will be slower. Search does not depend on the model: the correct page was among
the 4 passages for 19 of 20 questions before and 20 after, and every fact needed was there for 17
before and 18 after.

I chose Llama because it made something up once, not six times. When it fails it usually refuses. One
extra correct answer out of 25 would not be enough reason alone, and both models were compared on the
same questions, so a fresh set could change the gap. All 100 answers are in `results/`.

## Three worst failures (Llama, after the change)

1. **Says Project Work is worth 20 credits; it is 10 (Q9).** This is the one invented answer. The row
   reads "20 0 0 20 10" and the model took the weekly periods, not the credits. Next fix: turn table
   rows into sentences such as "AD8811 Project Work: 10 credits".
2. **Refuses "What is the total number of credits?" (Q1).** The passage with 183 was handed to it. A
   student would ask this first. Next fix: move programme totals into their own short passage.
3. **Refuses the operating system in Embedded Systems, Unit V (Q18).** The PDF prints this one course
   code with a space, "AD 8005", so the splitter missed it and labelled the whole course Parallel
   Computing. Next fix: accept the space. It is left unfixed here because repairing code to pass its
   own test would flatter the score.

The change also broke an easy question: the model now refuses to say that Engineering Graphics
carries 4 credits.

## Known limits

- Keyword search misses paraphrases that share no words with the syllabus.
- Small models are weak at arithmetic across tables.
- The automatic score looks for required facts. A person must read the answers and correct it.

## Universities

`universities/university_scores.xlsx` ranks 25 private universities for an AI enabled campus, using
their NIRF 2025 filings. Weights are editable. Rebuild it with `python universities/score.py`.

Built with Llama.
