"""PDF -> passages. Every passage remembers which pages it came from.

Two strategies are kept side by side so they can be compared fairly:

fixed   windows of 180 words, blind to structure (the "before")
course  splits at course and unit headings and writes the course name on top of
        every passage (the "after"). A syllabus names the course once and then runs
        for two pages, so a plain window about "UNIT V" often no longer says which
        course it belongs to.
"""
import re
from dataclasses import dataclass
from pypdf import PdfReader

MAX_WORDS, OVERLAP = 180, 30
COURSE = re.compile(r"^\s*([A-Z]{2}\d{4})\b\s*(.*)$")
UNIT = re.compile(r"^\s*UNIT\s*-?\s*([IVX]+)\b")
SEMESTER = re.compile(r"^\s*SEMESTER\s+([IVX]+)\b(.*)$")
SECTION = re.compile(
    r"^\s*(COURSE\s+)?(OBJECTIVES|OUTCOMES?|TEXT\s?BOOKS?|REFERENCES|"
    r"LIST OF EXPERIMENTS|SUGGESTIVE (EXPERIMENTS|EXERCISES)|SOFTWARE|HARDWARE)\b", re.I)


@dataclass
class Passage:
    id: int
    text: str
    pages: list


def read_lines(pdf_path):
    """[(page_number, line)] with whitespace tidied. Page numbers start at 1."""
    out = []
    for n, page in enumerate(PdfReader(pdf_path).pages, 1):
        for line in (page.extract_text() or "").splitlines():
            line = re.sub(r"\s+", " ", line).strip()
            if line and line != str(n):          # drop the printed page number
                out.append((n, line))
    return out


def _windows(words):
    """words: [(page, word)] -> overlapping windows of at most MAX_WORDS."""
    step = MAX_WORDS - OVERLAP
    for i in range(0, max(len(words) - OVERLAP, 1), step):
        yield words[i:i + MAX_WORDS]


def fixed(lines):
    words = [(p, w) for p, line in lines for w in line.split()]
    return [Passage(i, " ".join(w for _, w in win), sorted({p for p, _ in win}))
            for i, win in enumerate(_windows(words))]


def course(lines):
    passages, buf = [], []
    title = "Programme overview"

    def flush():
        nonlocal buf
        words = [(p, w) for p, line in buf for w in line.split()]
        for win in _windows(words) if words else []:
            text = f"[{title}] " + " ".join(w for _, w in win)
            passages.append(Passage(len(passages), text, sorted({p for p, _ in win})))
        buf = []

    for i, (page, line) in enumerate(lines):
        c, s = COURSE.match(line), SEMESTER.match(line)
        in_tables = title.startswith(("Programme", "Semester"))
        new_course = c and (not in_tables or re.search(r"\bL ?T ?P ?C\b", _ahead(lines, i)))
        if new_course:
            flush()
            name = c.group(2) or (lines[i + 1][1] if i + 1 < len(lines) else "")
            name = re.sub(r"\bL ?T ?P ?C\b.*$", "", name).strip(" -")
            title = f"Course {c.group(1)} {name}"
        elif s:
            flush()
            title = f"Semester {s.group(1)}{s.group(2)}".strip()
        elif UNIT.match(line) or SECTION.match(line):
            if sum(len(t.split()) for _, t in buf) > 60:   # do not make tiny passages
                flush()
        buf.append((page, line))
    flush()
    return passages


def _ahead(lines, i, n=8):
    return " ".join(t for _, t in lines[i:i + n])


STRATEGIES = {"fixed": fixed, "course": course}


def load(pdf_path, strategy):
    return STRATEGIES[strategy](read_lines(pdf_path))
