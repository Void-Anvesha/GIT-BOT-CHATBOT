import json
from pathlib import Path
from typing import List, Optional

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from dataclasses import dataclass

from doc_loader import iter_repo_documents

INDEX_DIR = Path(__file__).parent / "vector_index"
INDEX_FILE = INDEX_DIR / "index.faiss"
META_FILE = INDEX_DIR / "metadata.json"
EMBED_MODEL_NAME = "all-MiniLM-L6-v2"


@dataclass(frozen=True)
class Chunk:
    id: str
    title: str
    source: str
    url: str
    text: str


def _load_documents(path: Path) -> List[Chunk]:
    with path.open("r", encoding="utf-8") as f:
        docs = json.load(f)

    return [Chunk(id=str(d["id"]), title=d["title"], source=d.get("source",""), url=d.get("url",""), text=d["text"]) for d in docs]


def _load_repo_documents(kb_path: Optional[Path] = None, repo_path: Optional[Path] = None) -> List[Chunk]:
    if kb_path is not None:
        return _load_documents(kb_path)

    docs = []
    for doc in iter_repo_documents(root_path=repo_path):
        docs.append(Chunk(
            id=str(doc.get("id", doc.get("title", "unknown"))),
            title=str(doc.get("title", "Repository document")),
            source=str(doc.get("source", "Repository document")),
            url=str(doc.get("url", "")),
            text=str(doc.get("text", "")),
        ))
    return docs


def build_index(kb_path: Optional[Path] = None, repo_path: Optional[Path] = None):
    """Builds and saves a FAISS index from repository documents or the given JSON knowledge base."""
    INDEX_DIR.mkdir(exist_ok=True)

    docs = _load_repo_documents(kb_path=kb_path, repo_path=repo_path)
    texts = [f"{d.title}\n\n{d.text}" for d in docs]

    model = SentenceTransformer(EMBED_MODEL_NAME)
    embeddings = model.encode(texts, show_progress_bar=True, convert_to_numpy=True)

    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)
    faiss.normalize_L2(embeddings)
    index.add(embeddings)

    faiss.write_index(index, str(INDEX_FILE))

    meta = [d.__dict__ for d in docs]
    with META_FILE.open("w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False)

    return len(docs)


def _load_index():
    if not INDEX_FILE.exists() or not META_FILE.exists():
        return None, None

    index = faiss.read_index(str(INDEX_FILE))
    with META_FILE.open("r", encoding="utf-8") as f:
        meta = json.load(f)

    return index, meta


def query(question: str, top_k: int = 4):
    """Return top_k matching chunks for the question using the FAISS index."""
    index, meta = _load_index()
    if index is None:
        raise RuntimeError("Vector index not built. Call build_index() first.")

    model = SentenceTransformer(EMBED_MODEL_NAME)
    q_emb = model.encode([question], convert_to_numpy=True)
    faiss.normalize_L2(q_emb)

    D, I = index.search(q_emb, top_k)
    results = []
    for score, idx in zip(D[0], I[0]):
        if idx < 0 or idx >= len(meta):
            continue
        entry = meta[idx]
        results.append({
            "id": entry.get("id"),
            "title": entry.get("title"),
            "source": entry.get("source",""),
            "url": entry.get("url",""),
            "text": entry.get("text",""),
            "score": float(score),
        })

    return results
