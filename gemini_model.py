import os
from google import genai
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

model = genai.Client(api_key=API_KEY) if API_KEY else None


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


def ask_gemini(question: str, context: str) -> dict:
    """Answer using the repository context supplied by the API retriever."""

    prompt = (
        "You are a repository codebase assistant. Answer using only the retrieved repository context below.\n"
        "Do not claim you lack access to the project: the context is extracted from it.\n"
        "If the answer is not supported by the context, say exactly that you could not find it in the indexed files "
        "and name the closest files that were retrieved. Do not substitute general Git/GitHub advice.\n\n"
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
