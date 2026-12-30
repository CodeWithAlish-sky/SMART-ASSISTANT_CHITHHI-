"""RAG: answer from your own files.

Uses Gemini embeddings when a Gemini key exists, otherwise keyword search.
"""
import io
import json
import math
import re
from collections import Counter

from openai import OpenAI, OpenAIError

from .config import env
from .llm import SPECS
from .memory import db


def split_text(text: str, size: int = 900, overlap: int = 150) -> list[str]:
    text = re.sub(r"\s+", " ", text).strip()
    return [text[i:i + size] for i in range(0, len(text), size - overlap)] if text else []


def read_file(name: str, data: bytes) -> str:
    if name.lower().endswith(".pdf"):
        from pypdf import PdfReader
        return "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages)
    return data.decode("utf-8", errors="ignore")


def embed(texts: list[str]) -> list | None:
    key = env("GEMINI_API_KEY")
    if not key:
        return None
    client = OpenAI(api_key=key, base_url=SPECS["gemini"][1], timeout=60)
    model = env("GEMINI_EMBED_MODEL", "gemini-embedding-001")
    try:
        vectors = []
        for i in range(0, len(texts), 50):
            response = client.embeddings.create(model=model, input=texts[i:i + 50])
            vectors.extend(item.embedding for item in response.data)
        return vectors
    except OpenAIError:
        return None  # fall back to keyword search


def add_document(name: str, data: bytes) -> int:
    chunks = split_text(read_file(name, data))
    if not chunks:
        return 0
    vectors = embed(chunks) or [None] * len(chunks)
    with db() as c:
        c.execute("DELETE FROM chunks WHERE source = ?", (name,))
        c.executemany("INSERT INTO chunks VALUES (?, ?, ?)",
                      [(name, t, json.dumps(v) if v else None) for t, v in zip(chunks, vectors)])
    return len(chunks)


def cosine(a: list, b: list) -> float:
    norm = math.hypot(*a) * math.hypot(*b)
    return sum(x * y for x, y in zip(a, b)) / norm if norm else 0.0


def keyword_scores(query: str, texts: list[str]) -> list[float]:
    """BM25 ranking."""
    docs = [Counter(re.findall(r"\w+", t.lower())) for t in texts]
    average = sum(sum(d.values()) for d in docs) / len(docs)
    scores = [0.0] * len(docs)
    for word in set(re.findall(r"\w+", query.lower())):
        count = sum(word in d for d in docs)
        if not count:
            continue
        idf = math.log(1 + (len(docs) - count + 0.5) / (count + 0.5))
        for i, d in enumerate(docs):
            f = d[word]
            scores[i] += idf * f * 2.5 / (f + 1.5 * (0.25 + 0.75 * sum(d.values()) / average))
    return scores


def search(query: str, k: int = 3) -> list[tuple[str, str]]:
    with db() as c:
        rows = c.execute("SELECT source, text, embedding FROM chunks").fetchall()
    if not rows:
        return []
    vector = embed([query]) if all(r[2] for r in rows) else None
    if vector:
        scores = [cosine(vector[0], json.loads(r[2])) for r in rows]
    else:
        scores = keyword_scores(query, [r[1] for r in rows])
    best = sorted(zip(scores, rows), key=lambda pair: pair[0], reverse=True)[:k]
    return [(row[0], row[1]) for score, row in best if score > 0]
