"""
RAG store — BM25 keyword retrieval for historical bid documents.
Uses jieba Chinese word segmentation. No external API or model download needed.
"""

import math
import os
import pickle
from collections import Counter
from typing import Optional

import jieba

from doc_chunker import chunk_by_sections, chunk_file

# Paths
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
INDEX_DIR = os.path.join(DATA_DIR, "bm25_index")
HISTORICAL_DIR = os.path.join(DATA_DIR, "历史标书")

# BM25 parameters
K1 = 1.5
B = 0.75


def tokenize(text: str) -> list[str]:
    tokens = jieba.lcut(text.lower())
    return [t.strip() for t in tokens if t.strip()]


def _bm25_score(query_tokens: list[str], doc_tokens: list[str],
                idf: dict, avgdl: float) -> float:
    """Compute BM25 score for a single document."""
    dl = len(doc_tokens)
    tf = Counter(doc_tokens)
    score = 0.0
    for term in query_tokens:
        t = tf.get(term, 0)
        if t == 0:
            continue
        term_idf = idf.get(term, 0)
        numerator = t * (K1 + 1)
        denominator = t + K1 * (1 - B + B * dl / avgdl)
        score += term_idf * numerator / denominator
    return score


def _compute_idf(tokenized_corpus: list[list[str]], query_tokens: list[str]) -> dict:
    """Compute IDF for each query term."""
    N = len(tokenized_corpus)
    idf = {}
    for term in set(query_tokens):
        n = sum(1 for doc in tokenized_corpus if term in doc)
        idf[term] = math.log(1 + (N - n + 0.5) / (n + 0.5))
    return idf


class BidRAGStore:
    def __init__(self):
        self._ensure_dirs()
        self.documents: list[dict] = []
        self._tokenized_corpus: list[list[str]] = []
        self._load_index()

    def _ensure_dirs(self):
        os.makedirs(INDEX_DIR, exist_ok=True)
        os.makedirs(HISTORICAL_DIR, exist_ok=True)

    def _index_path(self):
        return os.path.join(INDEX_DIR, "bm25_index.pkl")

    def _load_index(self):
        path = self._index_path()
        if os.path.exists(path):
            try:
                with open(path, "rb") as f:
                    data = pickle.load(f)
                    self.documents = data.get("documents", [])
                    self._tokenized_corpus = data.get("tokenized_corpus", [])
            except Exception:
                pass

    def _save_index(self):
        with open(self._index_path(), "wb") as f:
            pickle.dump({
                "documents": self.documents,
                "tokenized_corpus": self._tokenized_corpus,
            }, f)

    def index_directory(self, directory: Optional[str] = None) -> int:
        """Index all .txt and .md files in the historical bids directory."""
        target_dir = directory or HISTORICAL_DIR
        if not os.path.isdir(target_dir):
            return 0

        indexed_count = 0
        existing_files = {d["source_file"] for d in self.documents}

        for filename in os.listdir(target_dir):
            if not filename.endswith((".txt", ".md")):
                continue
            if filename in existing_files:
                continue

            filepath = os.path.join(target_dir, filename)
            chunks = chunk_file(filepath)
            if not chunks:
                continue

            for chunk in chunks:
                self.documents.append({
                    "content": chunk["content"],
                    "section_title": chunk["section_title"],
                    "source_file": filename,
                })
                self._tokenized_corpus.append(tokenize(chunk["content"]))
                indexed_count += 1

        if indexed_count > 0:
            self._save_index()

        return indexed_count

    def index_text(self, text: str, source_name: str = "manual_input") -> int:
        """Index a single text document. Returns number of chunks."""
        chunks = chunk_by_sections(text)
        if not chunks:
            return 0

        for chunk in chunks:
            self.documents.append({
                "content": chunk["content"],
                "section_title": chunk["section_title"],
                "source_file": source_name,
            })
            self._tokenized_corpus.append(tokenize(chunk["content"]))

        self._save_index()
        return len(chunks)

    def search(self, query: str, n_results: int = 5) -> list[dict]:
        """Search for the most relevant bid sections using BM25."""
        if not self._tokenized_corpus or not self.documents:
            return []

        query_tokens = tokenize(query)
        avgdl = sum(len(d) for d in self._tokenized_corpus) / len(self._tokenized_corpus)
        idf = _compute_idf(self._tokenized_corpus, query_tokens)

        scored = []
        for idx, doc_tokens in enumerate(self._tokenized_corpus):
            score = _bm25_score(query_tokens, doc_tokens, idf, avgdl)
            if score > 0:
                scored.append((idx, score))

        scored.sort(key=lambda x: x[1], reverse=True)
        top_n = scored[:n_results]

        max_score = top_n[0][1] if top_n else 1.0

        output = []
        for idx, score in top_n:
            doc = self.documents[idx]
            output.append({
                "content": doc["content"],
                "section_title": doc["section_title"],
                "source_file": doc["source_file"],
                "score": score / max_score,
            })

        return output

    def count(self) -> int:
        return len(self.documents)

    def list_sources(self) -> list[str]:
        seen = set()
        result = []
        for doc in self.documents:
            fname = doc["source_file"]
            if fname not in seen:
                seen.add(fname)
                result.append(fname)
        return result

    def clear(self):
        self.documents = []
        self._tokenized_corpus = []
        self._save_index()

    def remove_source(self, source_file: str):
        keep_docs = []
        keep_corpus = []
        for i, doc in enumerate(self.documents):
            if doc["source_file"] != source_file:
                keep_docs.append(doc)
                keep_corpus.append(self._tokenized_corpus[i])
        self.documents = keep_docs
        self._tokenized_corpus = keep_corpus
        self._save_index()


# Singleton
_store: Optional[BidRAGStore] = None


def get_rag_store() -> BidRAGStore:
    global _store
    if _store is None:
        _store = BidRAGStore()
    return _store
