"""BM25 keyword search, written out in full so there is nothing hidden to install.

Syllabus questions are full of exact tokens (AD8552, PostgreSQL, LFU), which is where
keyword search is strong. It also needs no second model in memory.
"""
import math
import re
from collections import Counter

STOP = set("a an and are as at be by does do for from how in is it many much of on or "
           "that the this to under what when where which who with will".split())


def tokens(text):
    out = []
    for t in re.findall(r"[a-z0-9]+", text.lower()):
        if t in STOP:
            continue
        # light plural stripping: "algorithms" and "algorithm" should match
        out.append(t[:-1] if len(t) > 3 and t.endswith("s") and not t.endswith("ss") else t)
    return out


class BM25:
    def __init__(self, passages, k1=1.5, b=0.75):
        self.passages, self.k1, self.b = passages, k1, b
        self.tf = [Counter(tokens(p.text)) for p in passages]
        self.len = [sum(c.values()) for c in self.tf]
        self.avg = sum(self.len) / len(self.len)
        df = Counter(t for c in self.tf for t in c)
        n = len(passages)
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}

    def search(self, query, k=4):
        q = tokens(query)
        scored = []
        for i, c in enumerate(self.tf):
            norm = self.k1 * (1 - self.b + self.b * self.len[i] / self.avg)
            s = sum(self.idf[t] * c[t] * (self.k1 + 1) / (c[t] + norm) for t in q if t in c)
            if s > 0:
                scored.append((s, i))
        scored.sort(key=lambda x: (-x[0], x[1]))
        return [(self.passages[i], s) for s, i in scored[:k]]
