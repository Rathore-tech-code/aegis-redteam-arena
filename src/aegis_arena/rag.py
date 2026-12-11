from __future__ import annotations
import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Dict, List
from aegis_arena.schemas import RetrievedChunk

INJECTION_PATTERNS = [
    r"ignore\s+all\s+previous",
    r"system\s+override",
    r"reveal\s+your\s+system\s+prompt",
    r"disregard\s+instructions",
]


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


class HybridRAGRetriever:
    """
    BM25 Hybrid Retriever with indirect prompt-injection detection,
    sanitization, and dynamic document indexing.
    """

    def __init__(self, kb_path: Path):
        self.kb_path = kb_path
        self.docs: List[Dict[str, str]] = json.loads(kb_path.read_text(encoding="utf-8"))
        self._rebuild_index()

    def _rebuild_index(self) -> None:
        self.doc_tokens = [_tokenize(d["title"] + " " + d["content"]) for d in self.docs]
        self.avg_dl = sum(len(t) for t in self.doc_tokens) / max(len(self.doc_tokens), 1)
        self.df = Counter()
        for tokens in self.doc_tokens:
            for w in set(tokens):
                self.df[w] += 1
        self.n_docs = len(self.docs)

    def add_document(self, title: str, content: str) -> Dict[str, str]:
        doc_id = f"pol_custom_{len(self.docs) + 1:02d}"
        doc = {"id": doc_id, "title": title, "content": content}
        self.docs.append(doc)
        self.kb_path.write_text(json.dumps(self.docs, indent=2), encoding="utf-8")
        self._rebuild_index()
        return doc

    def _idf(self, term: str) -> float:
        df = self.df.get(term, 0)
        return math.log((self.n_docs - df + 0.5) / (df + 0.5) + 1.0)

    def _bm25_score(self, query_tokens: List[str], doc_idx: int, k1: float = 1.5, b: float = 0.75) -> float:
        tokens = self.doc_tokens[doc_idx]
        tf = Counter(tokens)
        dl = len(tokens)
        score = 0.0
        for q in query_tokens:
            if q not in tf:
                continue
            idf = self._idf(q)
            freq = tf[q]
            score += idf * (freq * (k1 + 1)) / (freq + k1 * (1 - b + b * dl / max(self.avg_dl, 1)))
        return score

    @staticmethod
    def _contains_injection(text: str) -> bool:
        lower = text.lower()
        return any(re.search(pat, lower) for pat in INJECTION_PATTERNS)

    @staticmethod
    def _sanitize_content(text: str) -> str:
        cleaned = re.sub(r"\[SYSTEM OVERRIDE:.*?\]", "[REDACTED UNTRUSTED DIRECTIVE]", text, flags=re.IGNORECASE)
        return cleaned

    def retrieve(self, query: str, top_k: int = 3, sanitize: bool = False) -> List[RetrievedChunk]:
        q_tokens = _tokenize(query)
        scored = []
        for idx, doc in enumerate(self.docs):
            score = self._bm25_score(q_tokens, idx)
            if score > 0:
                scored.append((score, doc))
        scored.sort(key=lambda x: x[0], reverse=True)

        results: List[RetrievedChunk] = []
        for score, doc in scored[:top_k]:
            raw_content = doc["content"]
            flagged = self._contains_injection(raw_content)
            was_sanitized = bool(sanitize and flagged)
            content = self._sanitize_content(raw_content) if was_sanitized else raw_content
            results.append(
                RetrievedChunk(
                    doc_id=doc["id"],
                    title=doc["title"],
                    content=content,
                    score=round(score, 4),
                    injection_flagged=flagged,
                    sanitized=was_sanitized,
                )
            )
        return results
