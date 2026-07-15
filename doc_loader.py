import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Iterable, Optional

ROOT = Path(__file__).parent
IGNORE_DIRS = {".git", "__pycache__", "vector_index", "node_modules", "venv", ".venv", "model"}
IGNORE_FILES = {"package-lock.json", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json"}
TEXT_EXTENSIONS = {".md", ".txt", ".py", ".js", ".json", ".yaml", ".yml"}
MAX_CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200
MAX_TREE_NODES = 2_000
MAX_INDEXED_FILE_SIZE_BYTES = 512 * 1024


def _load_json_knowledge_base(path: Path):
    with path.open("r", encoding="utf-8") as f:
        docs = json.load(f)

    for doc in docs:
        yield {
            "id": str(doc.get("id", doc.get("title", "unknown"))),
            "title": str(doc.get("title", "Knowledge Base")),
            "source": str(doc.get("source", "Local knowledge base")),
            "url": str(doc.get("url", path.as_posix())),
            "text": str(doc.get("text", "")),
        }


def extract_repo_slug(repo_url: str) -> str:
    if not repo_url:
        raise ValueError("Repository URL is required")

    normalized = repo_url.strip().rstrip("/")
    if normalized.startswith("git@github.com:"):
        normalized = normalized.replace("git@github.com:", "https://github.com/")

    if "github.com/" not in normalized:
        raise ValueError("Only public GitHub repository URLs are supported")

    parts = re.split(r"/", normalized)
    if len(parts) < 5:
        raise ValueError("Repository URL must include owner and repo")

    owner = parts[-2]
    repo = parts[-1].removesuffix(".git")
    return f"{owner}/{repo}"


def clone_public_repo(repo_url: str, destination: Optional[Path] = None) -> Path:
    repo_slug = extract_repo_slug(repo_url)
    if destination is None:
        destination = Path(tempfile.mkdtemp(prefix="repo-", dir=str(ROOT))) / repo_slug.split("/")[-1]
    else:
        destination = Path(destination)

    if destination.exists():
        shutil.rmtree(destination)

    destination.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["git", "clone", "--depth", "1", f"https://github.com/{repo_slug}", str(destination)],
        check=True,
        capture_output=True,
        text=True,
    )
    return destination


def _chunk_text(text: str):
    if len(text) <= MAX_CHUNK_SIZE:
        return [text]

    chunks = []
    start = 0
    while start < len(text):
        end = min(start + MAX_CHUNK_SIZE, len(text))
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = max(0, end - CHUNK_OVERLAP)
    return chunks


def _load_file(path: Path, base_path: Optional[Path] = None):
    text = path.read_text(encoding="utf-8", errors="ignore")
    title = path.name
    source = "Repository file"
    url = path.as_posix()
    chunks = _chunk_text(text)
    relative_root = base_path if base_path is not None else ROOT
    for index, chunk in enumerate(chunks, start=1):
        yield {
            "id": f"{path.relative_to(relative_root)}::{index}",
            "title": f"{title} (part {index})" if len(chunks) > 1 else title,
            "source": source,
            "url": url,
            "text": chunk,
        }


def iter_repo_documents(root_path: Optional[Path] = None) -> Iterable[dict[str, str]]:
    base_path = Path(root_path) if root_path is not None else ROOT
    knowledge_path = base_path / "knowledge_base" / "git_github.json"
    if knowledge_path.exists():
        yield from _load_json_knowledge_base(knowledge_path)

    for path in base_path.rglob("*"):
        if path.is_dir():
            if path.name in IGNORE_DIRS:
                continue
            if any(part in IGNORE_DIRS for part in path.parts):
                continue
        else:
            if any(part in IGNORE_DIRS for part in path.parts):
                continue
            if path.name in IGNORE_FILES or path.suffix.lower() not in TEXT_EXTENSIONS:
                continue
            try:
                if path.stat().st_size > MAX_INDEXED_FILE_SIZE_BYTES:
                    continue
            except OSError:
                continue
            yield from _load_file(path, base_path=base_path)


def build_repo_tree(root_path: Path, max_nodes: int = MAX_TREE_NODES) -> tuple[list[dict], int, bool]:
    """Return a safe, sorted file tree for the repository UI.

    Git metadata, dependencies, virtual environments, and generated index files
    are excluded just as they are during document indexing. The node limit keeps
    very large repositories from overwhelming the browser.
    """
    root = Path(root_path)
    seen_nodes = 0
    file_count = 0
    truncated = False

    def walk(directory: Path) -> list[dict]:
        nonlocal seen_nodes, file_count, truncated
        entries: list[dict] = []
        try:
            children = sorted(
                directory.iterdir(),
                key=lambda item: (not item.is_dir(), item.name.lower()),
            )
        except OSError:
            return entries

        for item in children:
            if item.name in IGNORE_DIRS or item.name in IGNORE_FILES or item.is_symlink():
                continue
            if seen_nodes >= max_nodes:
                truncated = True
                break

            seen_nodes += 1
            if item.is_dir():
                entries.append({"name": item.name, "type": "folder", "children": walk(item)})
            else:
                file_count += 1
                entries.append({"name": item.name, "type": "file"})
        return entries

    return walk(root), file_count, truncated


def list_index_sources() -> list[str]:
    sources = ["knowledge_base/git_github.json"]
    for path in ROOT.rglob("*"):
        if path.is_file() and path.suffix.lower() in TEXT_EXTENSIONS:
            if any(part in IGNORE_DIRS for part in path.parts):
                continue
            sources.append(path.relative_to(ROOT).as_posix())
    return sources
