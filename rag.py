import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


KNOWLEDGE_BASE_PATH = Path(__file__).parent / "knowledge_base" / "git_github.json"
STOP_WORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "how",
    "i",
    "in",
    "is",
    "it",
    "of",
    "on",
    "or",
    "that",
    "the",
    "this",
    "to",
    "use",
    "what",
    "when",
    "with",
}


@dataclass(frozen=True)
class RetrievedChunk:
    id: str
    title: str
    source: str
    url: str
    text: str
    score: float


def tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)?", text.lower())
    return [token for token in tokens if token not in STOP_WORDS and len(token) > 1]


def load_documents(path: Path = KNOWLEDGE_BASE_PATH) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8") as file:
        documents = json.load(file)

    return [
        {
            "id": str(document["id"]),
            "title": str(document["title"]),
            "source": str(document["source"]),
            "url": str(document["url"]),
            "text": str(document["text"]),
        }
        for document in documents
    ]


def _idf(documents: Iterable[dict[str, str]]) -> dict[str, float]:
    docs = list(documents)
    document_count = len(docs)
    frequencies: Counter[str] = Counter()

    for document in docs:
        frequencies.update(set(tokenize(f"{document['title']} {document['text']}")))

    return {
        token: math.log((1 + document_count) / (1 + count)) + 1
        for token, count in frequencies.items()
    }


def retrieve_context(question: str, top_k: int = 4) -> list[RetrievedChunk]:
    documents = load_documents()
    idf = _idf(documents)
    query_tokens = tokenize(question)

    if not query_tokens:
        return []

    query_counts = Counter(query_tokens)
    results: list[RetrievedChunk] = []

    for document in documents:
        document_tokens = tokenize(f"{document['title']} {document['text']}")
        document_counts = Counter(document_tokens)
        score = 0.0

        for token, query_count in query_counts.items():
            if token in document_counts:
                score += query_count * document_counts[token] * idf.get(token, 1.0)

        if score > 0:
            results.append(
                RetrievedChunk(
                    id=document["id"],
                    title=document["title"],
                    source=document["source"],
                    url=document["url"],
                    text=document["text"],
                    score=score,
                )
            )

    return sorted(results, key=lambda result: result.score, reverse=True)[:top_k]


def format_context(chunks: list[RetrievedChunk]) -> str:
    if not chunks:
        return "No local knowledge-base snippets matched the question."

    formatted_chunks = []
    for index, chunk in enumerate(chunks, start=1):
        formatted_chunks.append(
            f"[{index}] {chunk.title}\n"
            f"Source: {chunk.source} ({chunk.url})\n"
            f"{chunk.text}"
        )

    return "\n\n".join(formatted_chunks)
