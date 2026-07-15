import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).parent
IGNORE_DIRS = {".git", "__pycache__", "vector_index", "node_modules", "venv", ".venv"}
PYTHON_EXTENSIONS = {".py"}
JS_EXTENSIONS = {".js", ".jsx", ".ts", ".tsx"}


def _filter_paths(path: Path) -> bool:
    if any(part in IGNORE_DIRS for part in path.parts):
        return False
    return path.suffix.lower() in PYTHON_EXTENSIONS.union(JS_EXTENSIONS)


def _extract_imports_python(text: str) -> list[str]:
    imports = []
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("import "):
            imports.extend([token.split(".")[0] for token in line.replace("import ", "").split(",")])
        elif line.startswith("from "):
            match = re.match(r"from\s+([\w\.]+)", line)
            if match:
                imports.append(match.group(1).split(".")[0])
    return imports


def _extract_imports_js(text: str) -> list[str]:
    imports = []
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("import "):
            match = re.search(r"from\s+[\'\"]([^\'\"]+)[\'\"]", line)
            if match:
                imports.append(match.group(1))
        elif line.startswith("const ") or line.startswith("let ") or line.startswith("var "):
            if "require(" in line:
                match = re.search(r"require\([\'\"]([^\'\"]+)[\'\"]\)", line)
                if match:
                    imports.append(match.group(1))
    return imports


def build_dependency_graph() -> dict[str, Any]:
    graph: dict[str, list[str]] = {}
    for path in ROOT.rglob("*"):
        if not path.is_file() or not _filter_paths(path):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        if path.suffix.lower() in PYTHON_EXTENSIONS:
            imports = _extract_imports_python(text)
        else:
            imports = _extract_imports_js(text)
        key = path.relative_to(ROOT).as_posix()
        graph[key] = imports
    return graph


def summarize_dependency_graph(graph: dict[str, list[str]]) -> str:
    total_files = len(graph)
    total_edges = sum(len(targets) for targets in graph.values())
    top_importers = sorted(graph.items(), key=lambda item: len(item[1]), reverse=True)[:5]
    lines = [
        f"Repository dependency graph contains {total_files} source files and {total_edges} import relationships.",
        "Top importer files:"
    ]
    for file_path, targets in top_importers:
        lines.append(f"- {file_path}: {len(targets)} imports")
    return "\n".join(lines)
