import json
import math
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List, Optional

from dotenv import load_dotenv
from google import genai
from google.genai import types

from doc_loader import iter_repo_documents

load_dotenv()

INDEX_DIR = Path(__file__).parent / "vector_index"
INDEX_FILE = INDEX_DIR / "embeddings.json"
META_FILE = INDEX_DIR / "metadata.json"
EMBED_MODEL_NAME = os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001")
EMBED_DIMENSIONS = 768
EMBED_BATCH_SIZE = 50


@dataclass(frozen=True)
class Chunk:
    id: str
    title: str
    source: str
    url: str
    text: str


def _load_documents(path: Path) -> List[Chunk]:
    with path.open("r", encoding="utf-8") as file:
        docs = json.load(file)

    return [
        Chunk(
            id=str(doc["id"]),
            title=doc["title"],
            source=doc.get("source", ""),
            url=doc.get("url", ""),
            text=doc["text"],
        )
        for doc in docs
    ]


def _load_repo_documents(
    kb_path: Optional[Path] = None,
    repo_path: Optional[Path] = None,
) -> List[Chunk]:
    if kb_path is not None:
        return _load_documents(kb_path)

    return [
        Chunk(
            id=str(doc.get("id", doc.get("title", "unknown"))),
            title=str(doc.get("title", "Repository document")),
            source=str(doc.get("source", "Repository document")),
            url=str(doc.get("url", "")),
            text=str(doc.get("text", "")),
        )
        for doc in iter_repo_documents(root_path=repo_path)
    ]


def _get_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is required to build and search the repository index.")
    return genai.Client(api_key=api_key)


def _normalize(values: list[float]) -> list[float]:
    magnitude = math.sqrt(sum(value * value for value in values))
    if magnitude == 0:
        return values
    return [value / magnitude for value in values]


def _embed_texts(texts: list[str], task_type: str) -> list[list[float]]:
    if not texts:
        return []

    client = _get_client()
    vectors: list[list[float]] = []
    config = types.EmbedContentConfig(
        task_type=task_type,
        output_dimensionality=EMBED_DIMENSIONS,
    )

    for start in range(0, len(texts), EMBED_BATCH_SIZE):
        response = client.models.embed_content(
            model=EMBED_MODEL_NAME,
            contents=texts[start : start + EMBED_BATCH_SIZE],
            config=config,
        )
        vectors.extend(_normalize(list(item.values)) for item in response.embeddings)

    if len(vectors) != len(texts):
        raise RuntimeError("The embedding service returned an unexpected number of vectors.")
    return vectors


def _write_json_atomic(path: Path, value: object) -> None:
    temporary_path = path.with_suffix(path.suffix + ".tmp")
    with temporary_path.open("w", encoding="utf-8") as file:
        json.dump(value, file, ensure_ascii=False)
    temporary_path.replace(path)


def build_index(kb_path: Optional[Path] = None, repo_path: Optional[Path] = None):
    """Build a lightweight repository index using hosted Gemini embeddings."""
    docs = _load_repo_documents(kb_path=kb_path, repo_path=repo_path)
    if not docs:
        raise RuntimeError("No supported repository documents were found to index.")

    texts = [f"{doc.title}\n\n{doc.text}" for doc in docs]
    embeddings = _embed_texts(texts, task_type="RETRIEVAL_DOCUMENT")

    INDEX_DIR.mkdir(exist_ok=True)
    _write_json_atomic(INDEX_FILE, embeddings)
    _write_json_atomic(META_FILE, [asdict(doc) for doc in docs])
    return len(docs)


def _load_index():
    if not INDEX_FILE.exists() or not META_FILE.exists():
        return None, None

    with INDEX_FILE.open("r", encoding="utf-8") as file:
        embeddings = json.load(file)
    with META_FILE.open("r", encoding="utf-8") as file:
        metadata = json.load(file)

    if len(embeddings) != len(metadata):
        raise RuntimeError("The repository index is incomplete. Rebuild it and try again.")
    return embeddings, metadata


def query(question: str, top_k: int = 4):
    """Return the repository chunks with the highest cosine similarity."""
    embeddings, metadata = _load_index()
    if embeddings is None:
        raise RuntimeError("Vector index not built. Call build_index() first.")

    query_vector = _embed_texts([question], task_type="RETRIEVAL_QUERY")[0]
    scored = [
        (sum(left * right for left, right in zip(query_vector, vector)), index)
        for index, vector in enumerate(embeddings)
    ]
    scored.sort(key=lambda item: item[0], reverse=True)

    results = []
    for score, index in scored[: max(0, top_k)]:
        entry = metadata[index]
        results.append(
            {
                "id": entry.get("id"),
                "title": entry.get("title"),
                "source": entry.get("source", ""),
                "url": entry.get("url", ""),
                "text": entry.get("text", ""),
                "score": float(score),
            }
        )
    return results
