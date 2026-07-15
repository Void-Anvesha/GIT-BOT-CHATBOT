from typing import Tuple

INTENT_KEYWORDS = {
    "git_command": ["git clone", "git commit", "git push", "git pull", "branch", "merge", "rebase", "checkout", "stash", "remote"],
    "repo_question": ["repository", "repo", "codebase", "project", "folder", "structure", "files"],
    "code_explain": ["explain", "how does", "what does", "function", "class", "module", "script", "implementation", "logic"],
    "workflow": ["bug", "fix", "patch", "pull request", "pr", "release notes", "deploy", "review", "task"],
    "security": ["security", "vulnerability", "scan", "exploit", "CVE", "attack"],
}

DEFAULT_INTENT = "documentation"


def classify_intent(prompt: str) -> Tuple[str, str]:
    normalized = prompt.lower()
    for intent, tokens in INTENT_KEYWORDS.items():
        for token in tokens:
            if token in normalized:
                return intent, _intent_description(intent)
    return DEFAULT_INTENT, _intent_description(DEFAULT_INTENT)


def _intent_description(intent: str) -> str:
    descriptions = {
        "git_command": "Git command support and repository workflow guidance.",
        "repo_question": "Repository-level questions about project structure and files.",
        "code_explain": "Code explanation and implementation detail support.",
        "workflow": "Multi-step workflow support such as bug fixes, PR generation, and release notes.",
        "security": "Security and vulnerability guidance.",
        "documentation": "General documentation and knowledge base answers.",
    }
    return descriptions.get(intent, "General assistance.")
