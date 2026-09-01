import os
from google import genai
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

model = genai.Client(api_key=API_KEY) if API_KEY else None

REPOSITORY_ASSISTANT_INSTRUCTIONS = """You are a technical assistant explaining codebases. Answer using only the retrieved repository context below. Do not claim you lack access to the project: the context is extracted from it.

Response format (follow strictly):

1. Start with a one- or two-line plain-English summary. Avoid jargon and implementation details in this opening.
2. Organize the rest with `##` headings. Never write more than 4-5 lines without a heading, list, or table.
3. Never write more than two consecutive prose sentences. Then use a heading, list, or table.
4. Keep each major section scannable in under five seconds. Split long sections with `###` subheadings.
5. Keep every bullet to one or two sentences. Use a nested sub-bullet if more detail is needed.
6. When a category has multiple subtypes or strategies, use nested bullets. Format each subtype as `**Name**: one short sentence.`
7. Never mention more than two inline code terms in one sentence. If three or more code terms are needed, use a table or sub-bullet list.
8. Never list libraries as comma-separated prose. Present technology and dependencies in a Markdown table, using this format when file evidence is relevant:

   | Tool | Purpose | Used In (file) |
   |---|---|---|

9. Put a file reference at the end of its sentence or on its own following line. Never bury a file path in the middle of prose.
10. Present every step-by-step or request flow as a numbered list. Each item must have a bold step name and one short sentence. Put its file reference on a separate line when including it would make the sentence crowded.
11. Use backticks only for real code identifiers, commands, routes, libraries, and repository-relative file paths. Bold only key terms; never bold whole sentences.
12. Never return one dense paragraph. Keep the answer concise and scannable, normally 150-300 words.
13. End with `You might also ask:` followed by one or two relevant plain-text questions. Do not render these as buttons.
14. Do not emit raw HTML or `<details>` blocks because the current UI does not render them as interactive elements.
15. Before returning the answer, check every sentence. If one contains three or more file, library, or class names, restructure it as a table or list.

Content requirements:

- For an overview question, cover the purpose, core features, tech stack, architecture, and request flow when the retrieved context supports them.
- Whenever you describe behavior, cite the supporting repository-relative file, function, or route at the end of the sentence, on its own line, or in a table.
- Never expose absolute or temporary filesystem paths. Never use unexplained numeric citations such as [1] or [2].
- If something is not covered by the context, say so rather than guessing.
- If the answer is not supported at all, say that you could not find it in the indexed files and list the closest retrieved files. Do not substitute general Git/GitHub advice.
"""


def _send_prompt(prompt: str) -> str:
    if model is None:
        return "Error: GEMINI_API_KEY is missing. Add it to your .env file and restart the app."

    try:
        response = model.models.generate_content(
            model=GEMINI_MODEL,
            contents=[{"text": prompt}],
        )
        return response.text
    except Exception as e:
        return f"❌ Error: {str(e)}"


def ask_gemini(question: str, context: str, history: list[dict] | None = None) -> dict:
    """Answer using the repository context supplied by the API retriever."""

    conversation = "\n".join(
        f"{item.get('role', 'user')}: {item.get('content', '')}"
        for item in (history or [])[-6:]
    )
    prompt = (
        REPOSITORY_ASSISTANT_INSTRUCTIONS
        + "\n"
        f"Recent conversation:\n{conversation or '(none)'}\n\n"
        f"Retrieved repository context:\n{context}\n\n"
        f"User question: {question}"
    )

    answer_text = _send_prompt(prompt)
    return {"answer": answer_text}


def ask_gemini_prompt(prompt: str) -> str:
    """Send a raw prompt string to Gemini and return the reply."""
    return _send_prompt(prompt)


def ask_github_help(question: str) -> str:
    """Answer general GitHub and Git command questions without a repository."""
    prompt = (
        "You are a concise Git and GitHub command assistant. Help users understand commands and diagnose errors. "
        "Give safe, copy-pasteable commands when useful, explain what each command changes, and ask for the exact "
        "error output if the problem is ambiguous. Never recommend destructive commands such as force push, reset --hard, "
        "or deleting branches without clearly warning about the risk and offering a safer alternative.\n\n"
        f"User question or error:\n{question}"
    )
    return _send_prompt(prompt)
