from typing import Any

from intent_router import classify_intent
from gemini_model import REPOSITORY_ASSISTANT_INSTRUCTIONS, ask_gemini_prompt
from rag_index import query as vector_query
from doc_loader import iter_repo_documents
from architecture import build_dependency_graph, summarize_dependency_graph


def _format_retrieved_context(hits: list[dict[str, Any]]) -> str:
    if not hits:
        return "No relevant repository or knowledge-base snippets were found."

    formatted = []
    for hit in hits:
        path = str(hit.get("id") or hit.get("title", "Unknown file")).rsplit("::", 1)[0]
        formatted.append(
            f"<repository_file path=\"{path}\" title=\"{hit['title']}\">\n"
            f"{hit['text']}\n"
            "</repository_file>"
        )
    return "\n\n".join(formatted)


def create_agent_response(question: str, top_k: int = 8, history: list[dict] | None = None) -> dict[str, Any]:
    intent, description = classify_intent(question)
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
        REPOSITORY_ASSISTANT_INSTRUCTIONS
        + "\n"
        + f"Intent: {intent}\n"
        + f"Intent description: {description}\n\n"
        + f"Context:\n{context}\n\n"
        + "Recent conversation:\n"
        + "\n".join(f"{item.get('role', 'user')}: {item.get('content', '')}" for item in (history or [])[-6:])
        + "\n\n"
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





## explain this file what it does 
# This file acts as the main “agent brain” for your GitHub assistant.

# What it does:

# It receives a user question.
# It decides what kind of request it is using the intent router.
# It retrieves relevant context from the repository index.
# It builds a prompt for the Gemini model.
# It returns an answer along with the retrieved context.
# Key parts:

# Helper function: _format_retrieved_context
# Takes a list of retrieved chunks/hits.
# Formats them into a readable string.
# If no relevant results are found, it returns a fallback message.
# Main function: create_agent_response(question, top_k=4)
# This is the core function.
# It:
# classifies the question intent,
# searches the vector index for relevant repository context,
# builds instructions based on the intent,
# sends everything to Gemini,
# and returns the final answer.



## How the user intent is understood?

# The user intent is understood through the function call to classify_intent(question).

# That means:

# the app takes the user’s question text,
# passes it to the intent router,
# and the router tries to determine what kind of request it is.
# In your code, this happens here:

# intent, description = classify_intent(question)
# The returned values are:

# intent: the category of the request, such as workflow, code_explain, security, or something else
# description: a short explanation of that intent
# Then the code uses that intent to decide how to shape the prompt and instructions for Gemini.

# So in simple terms:

# the question is analyzed,
# its intention is classified,
# and the system adapts its response style accordingly.



## It is not even calling an agent then how does it sends the retrieved context & answer back?

#It is not using a real external “agent” framework here. Instead, this file acts like a small orchestration layer.

# Here is the flow:

# It receives the question.
# It classifies the intent.
# It calls the retrieval function from the vector search layer.
# It formats the retrieved context into a readable block.
# It builds a prompt for Gemini.
# Gemini generates the answer.
# The function returns a dictionary containing:
# intent
# description
# context
# answer
# So the “sending back” happens because the function returns the values directly to the caller, not because it is invoking a separate agent service.

# In simple words:

# “agent” here means the Python function itself
# it gathers context, sends it to the model, and returns the result as a response object
