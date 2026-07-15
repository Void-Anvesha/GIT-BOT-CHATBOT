from typing import Any

from intent_router import classify_intent
from gemini_model import ask_gemini_prompt
from rag_index import query as vector_query
from doc_loader import iter_repo_documents
from architecture import build_dependency_graph, summarize_dependency_graph


def _format_retrieved_context(hits: list[dict[str, Any]]) -> str:
    if not hits:
        return "No relevant repository or knowledge-base snippets were found."

    formatted = []
    for i, hit in enumerate(hits, start=1):
        formatted.append(
            f"[{i}] {hit['title']}\nSource: {hit.get('source','')} ({hit.get('url','')})\n{hit['text']}"
        )
    return "\n\n".join(formatted)


def create_agent_response(question: str, top_k: int = 4) -> dict[str, Any]:
    intent, description = classify_intent(question)
    agent_prompt = [
        "You are a development agent for a GitHub codebase. Your task is to answer questions, propose workflows,",
        "and describe steps using repository context, code structure, and documentation. Be concise and action-oriented.",
    ]

    try:
        hits = vector_query(question, top_k=top_k)
        context = _format_retrieved_context(hits)
    except RuntimeError:
        context = "No vector index available. You may need to build the index first."

    if intent == "workflow":
        instructions = (
            "You should provide a multi-step workflow for the user's request. "
            "When the user asks about a bug fix, PR creation, or release notes, list the steps clearly."
        )
    elif intent == "code_explain":
        instructions = (
            "Explain the relevant code or repository behavior using available context. "
            "Focus on how the code works and why it is structured this way."
        )
    elif intent == "security":
        instructions = (
            "Highlight security considerations or potential vulnerabilities. "
            "Recommend remediation steps if the request is about secure coding or scanning."
        )
    else:
        instructions = "Answer the user's question using the retrieved context and the repository knowledge base."

    prompt = (
        "\n".join(agent_prompt)
        + "\n\n"
        + f"Intent: {intent}\n"
        + f"Intent description: {description}\n\n"
        + f"Context:\n{context}\n\n"
        + f"User request: {question}\n\n"
        + f"Instructions: {instructions}"
    )

    answer = ask_gemini_prompt(prompt)
    return {
        "intent": intent,
        "description": description,
        "context": context,
        "answer": answer,
    }


def build_repo_agent_index() -> dict[str, Any]:
    docs = list(iter_repo_documents())
    count = len(docs)
    # build a temporary index and return stats, actual build happens in rag_index
    return {"documents_indexed": count}
