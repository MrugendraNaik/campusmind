"""Question in, answer and page numbers out."""
import re
import time
from pathlib import Path

from . import chunking, llm, retrieval

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "data" / "anna_university_btech_aids_r2017.pdf"
DEFAULT_MODEL = "qwen2.5:1.5b"
REFUSAL = "NOT IN DOCUMENT"
SYSTEM = (
    "You answer questions about a university syllabus. Use only the passages given. "
    "Reply in one or two short sentences and copy numbers, codes and names exactly. "
    f"If the passages do not contain the answer, reply with exactly: {REFUSAL}")


def is_refusal(answer):
    """A refusal is short. A long reply that states facts and then says something is "not
    specified" is still an answer, and must be judged as one."""
    if REFUSAL in answer.upper():
        return True
    return len(answer.split()) <= 20 and bool(re.search(
        r"not in (the )?document|not (mentioned|provided|specified|stated|given|contain)|"
        r"do(es)? not (contain|mention|provide|specify|include)|no information", answer, re.I))


class Assistant:
    def __init__(self, model=DEFAULT_MODEL, strategy="course", k=4, pdf=PDF):
        self.index = retrieval.BM25(chunking.load(str(pdf), strategy))
        self.k, self.model = k, llm.load(model)

    def ask(self, question):
        start = time.perf_counter()
        hits = [p for p, _ in self.index.search(question, self.k)]
        context = "\n\n".join(
            f"Passage {i} (page {'-'.join(map(str, p.pages))}):\n{p.text}"
            for i, p in enumerate(hits, 1))
        answer = self.model.chat(SYSTEM, f"{context}\n\nQuestion: {question}\nAnswer:")
        return {"question": question, "answer": answer, "refused": is_refusal(answer),
                "seconds": time.perf_counter() - start,
                "sources": [{"pages": p.pages, "text": p.text} for p in hits]}
