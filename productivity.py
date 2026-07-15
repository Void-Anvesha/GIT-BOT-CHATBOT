import re
from pathlib import Path
from typing import Any

from architecture import build_dependency_graph, summarize_dependency_graph
from doc_loader import list_index_sources
from gemini_model import ask_gemini_prompt
from rag_index import query as vector_query

ROOT = Path(__file__).parent
IGNORE_DIRS = {".git", "__pycache__", "vector_index", "node_modules", "venv", ".venv"}
TEXT_EXTENSIONS = {".py", ".js", ".ts", ".tsx", ".jsx", ".md", ".txt", ".json", ".yaml", ".yml"}


SECURITY_PATTERNS = [
    (re.compile(r"\beval\s*\("), "Use of eval() can lead to code injection."),
    (re.compile(r"\bexec\s*\("), "Use of exec() can execute arbitrary code."),
    (re.compile(r"os\.system\s*\("), "Shell execution may be unsafe; prefer subprocess with proper escaping."),
    (re.compile(r"subprocess\.(Popen|call|run)\s*\("), "Subprocess calls can be risky if input is not validated."),
    (re.compile(r"pickle\.load\s*\("), "Untrusted pickle loading can execute arbitrary code."),
    (re.compile(r"(PASSWORD|SECRET|API_KEY|TOKEN)\s*[:=]"), "Possible hardcoded secret or credential."),
]


def _filter_paths(path: Path) -> bool:
    if any(part in IGNORE_DIRS for part in path.parts):
        return False
    return path.suffix.lower() in TEXT_EXTENSIONS


def scan_security_issues() -> list[dict[str, Any]]:
    issues = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or not _filter_paths(path):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for pattern, message in SECURITY_PATTERNS:
            for match in pattern.finditer(text):
                start = match.start()
                snippet = text[max(0, start - 40): start + 40].replace("\n", " ")
                issues.append({
                    "file": path.relative_to(ROOT).as_posix(),
                    "pattern": pattern.pattern,
                    "message": message,
                    "snippet": snippet,
                })
    return issues


def _retrieve_context(question: str, top_k: int):
    try:
        hits = vector_query(question, top_k=top_k)
        if not hits:
            return "No relevant context found from the repository or knowledge base."
        return "\n\n".join(
            f"[{i}] {hit['title']}\nSource: {hit.get('source','')} ({hit.get('url','')})\n{hit.get('text','')}"
            for i, hit in enumerate(hits, start=1)
        )
    except RuntimeError:
        return "Vector index not built. Build the index before requesting AI productivity tools."


def review_code(question: str, top_k: int = 4) -> dict[str, Any]:
    context = _retrieve_context(question, top_k)
    prompt = (
        "You are an AI code reviewer and developer productivity assistant.\n"
        "Review the code or repository request below for correctness, maintainability, and security.\n"
        f"Context:\n{context}\n\nUser request: {question}\n\n"
        "Provide a concise review with findings, improvement suggestions, and any potential problems."
    )
    answer = ask_gemini_prompt(prompt)
    return {"context": context, "answer": answer}


def generate_tests(question: str, top_k: int = 4) -> dict[str, Any]:
    context = _retrieve_context(question, top_k)
    prompt = (
        "You are an AI test generation assistant.\n"
        "Using the retrieved code and repository context, write a set of tests or test ideas.\n"
        f"Context:\n{context}\n\nUser request: {question}\n\n"
        "Provide test descriptions, sample assertions, or example unit test code."
    )
    answer = ask_gemini_prompt(prompt)
    return {"context": context, "answer": answer}


def weekly_engineering_summary() -> dict[str, Any]:
    graph = build_dependency_graph()
    summary_text = summarize_dependency_graph(graph)
    sources = list_index_sources()
    prompt = (
        "You are an AI engineering summarization assistant.\n"
        "Summarize the current state of this codebase for a weekly engineering update.\n"
        f"Dependency summary:\n{summary_text}\n\n"
        f"Indexed source files:\n{len(sources)}\n\n"
        "Mention likely areas of complexity, testing needs, and architecture observations."
    )
    answer = ask_gemini_prompt(prompt)
    return {"summary": summary_text, "answer": answer}
