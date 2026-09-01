import os

import streamlit as st
import requests
from dotenv import load_dotenv

load_dotenv()
BASE_API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="GitHub Helper Chatbot", page_icon="🤖", layout="wide")


def api_request(method, path, **kwargs):
    """Call the FastAPI service and show an actionable error if it is offline."""
    try:
        return requests.request(
            method,
            f"{BASE_API_URL}{path}",
            timeout=120,
            **kwargs,
        )
    except requests.ConnectionError:
        st.error(
            f"Cannot connect to the API at {BASE_API_URL}. "
            "Start it in another terminal with `uvicorn api:app --reload --port 8000`, "
            "then try again."
        )
        st.stop()
    except requests.Timeout:
        st.error("The API request timed out. Check the API terminal for errors, then try again.")
        st.stop()


def inject_custom_css():
    st.markdown(
        """
        <style>
        :root {
            --bg: #040b1a;
            --panel: rgba(17, 24, 39, 0.9);
            --panel-soft: rgba(15, 23, 42, 0.78);
            --border: rgba(148, 163, 184, 0.2);
            --text: #e5eefb;
            --muted: #a5b4cc;
            --primary: #2f7df6;
            --primary-2: #7c3aed;
            --success: #22c55e;
            --warning: #fbbf24;
            --danger: #ef4444;
        }

        html, body, [data-testid="stAppViewContainer"] {
            background: radial-gradient(circle at top, rgba(47, 125, 246, 0.18), transparent 30%),
                        linear-gradient(180deg, #020812 0%, #06111d 100%);
            color: var(--text);
        }

        .stApp {
            max-width: 1200px;
            margin: 0 auto;
            padding-bottom: 3rem;
        }

        .main .block-container {
            padding-top: 2.2rem;
            padding-left: 1.5rem;
            padding-right: 1.5rem;
        }

        h1 {
            font-size: 3.1rem !important;
            font-weight: 800 !important;
            letter-spacing: -0.05em !important;
            margin-bottom: 0.25rem !important;
        }

        .subtitle {
            color: var(--muted);
            font-size: 1.1rem;
            margin-bottom: 1.5rem;
        }

        .card {
            background: rgba(15, 23, 42, 0.85);
            border: 1px solid var(--border);
            border-radius: 18px;
            padding: 1.1rem 1.2rem;
            box-shadow: 0 10px 25px rgba(15, 23, 42, 0.18);
            backdrop-filter: blur(10px);
        }

        div[data-testid="stRadio"] > div {
            display: flex;
            gap: 0.7rem;
            flex-wrap: wrap;
            margin-top: 0.5rem;
        }

        div[data-testid="stRadio"] label {
            background: rgba(15, 23, 42, 0.78);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 0.7rem 1rem;
            color: var(--text);
        }

        div[data-testid="stRadio"] label > div:first-child {
            margin-right: 0.55rem;
        }

        .stButton > button, .stDownloadButton > button {
            background: linear-gradient(135deg, rgba(47,125,246,0.18), rgba(124,58,237,0.22));
            border: 1px solid rgba(148, 163, 184, 0.25);
            color: var(--text);
            border-radius: 12px;
            font-weight: 600;
            padding: 0.75rem 1.2rem;
            transition: all 0.2s ease;
        }

        .stButton > button:hover {
            transform: translateY(-1px);
            box-shadow: 0 8px 18px rgba(47, 125, 246, 0.24);
            border-color: rgba(148, 163, 184, 0.4);
        }

        .primary-button > button {
            background: linear-gradient(135deg, var(--primary), var(--primary-2));
            color: white;
            font-weight: 700;
            border: none;
            box-shadow: 0 14px 24px rgba(47, 125, 246, 0.25);
        }

        [data-testid="stTextInputRootElement"], [data-testid="stSelectbox"], [data-testid="stTextAreaRootElement"] > div {
            border-radius: 12px;
            border: 1px solid var(--border);
            background: rgba(15, 23, 42, 0.72);
        }

        .stTextInput input, .stSelectbox select, textarea {
            background: transparent !important;
            color: var(--text) !important;
        }

        .status-box {
            background: linear-gradient(135deg, rgba(47, 125, 246, 0.15), rgba(15, 23, 42, 0.8));
            border: 1px solid rgba(59, 130, 246, 0.35);
            border-radius: 12px;
            padding: 0.8rem 1rem;
            color: var(--text);
            margin-top: 0.5rem;
        }

        .status-box.success {
            background: linear-gradient(135deg, rgba(34, 197, 94, 0.12), rgba(15, 23, 42, 0.8));
            border-color: rgba(34, 197, 94, 0.35);
        }

        .status-box.warning {
            background: linear-gradient(135deg, rgba(251, 191, 36, 0.12), rgba(15, 23, 42, 0.8));
            border-color: rgba(251, 191, 36, 0.35);
        }

        .prompt-box {
            background: rgba(15, 23, 42, 0.78);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 0.75rem 1rem;
            color: var(--muted);
        }

        .small-muted {
            color: var(--muted);
            font-size: 0.9rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


inject_custom_css()

st.title("GitHub Helper Chatbot 🤖")
st.caption("Ask grounded questions about a repo, a folder, or a GitHub workflow.")

if "selected_folder" not in st.session_state:
    st.session_state.selected_folder = ""


def clear_folder():
    st.session_state.selected_folder = ""


with st.container():
    source_mode = st.radio(
        "Choose repository source",
        ["Local folder", "GitHub repository URL"],
        horizontal=True,
    )

    repo_url = ""
    folder_path = ""

    if source_mode == "GitHub repository URL":
        repo_url = st.text_input(
            "GitHub repository URL",
            placeholder="https://github.com/owner/repo",
        )
    else:
        st.caption("Enter the absolute path of a local folder to analyze")
        col1, col2 = st.columns([4, 1])
        with col1:
            st.text_input(
                "Repository folder",
                key="selected_folder",
                placeholder=r"C:\path\to\repository",
                label_visibility="collapsed",
            )
        with col2:
            st.button(
                "Clear selection",
                use_container_width=True,
                on_click=clear_folder,
            )

        if st.session_state.selected_folder:
            st.success(f"Selected folder: {st.session_state.selected_folder}")
            st.caption("This folder will be indexed before your question is answered.")
        else:
            st.markdown("<div class='status-box warning'>No folder selected yet</div>", unsafe_allow_html=True)
        folder_path = st.session_state.selected_folder

    mode = st.selectbox(
        "Select mode",
        [
            "General QA",
            "Code Review",
            "Test Generation",
            "Security Scan",
            "Weekly Summary",
        ],
    )

    question = ""
    if mode in {"General QA", "Code Review", "Test Generation"}:
        question = st.text_area(
            "Enter your question or request:",
            placeholder="Example: Explain the app architecture and the main data flow.",
            height=120,
        )

    st.markdown("<div class='prompt-box'>Tip: choose a repo first, then ask a narrow technical question for the best results.</div>", unsafe_allow_html=True)

    run_col, _ = st.columns([1, 3])
    with run_col:
        run_clicked = st.button("Run", use_container_width=True, type="primary")

    if run_clicked:
        if source_mode == "Local folder" and not folder_path:
            st.warning("Please select a local folder first.")
            st.stop()
        if source_mode == "GitHub repository URL" and not repo_url:
            st.warning("Please enter a GitHub repository URL first.")
            st.stop()
        if mode in {"General QA", "Code Review", "Test Generation"} and not question:
            st.warning("Please enter a question.")
        else:
            endpoint = None
            payload = None
            if source_mode == "GitHub repository URL" and repo_url:
                build_resp = api_request(
                    "POST",
                    "/build-index",
                    json={"source_type": "github", "repo_url": repo_url},
                )
                if build_resp.status_code != 200:
                    st.error(f"Index build failed: {build_resp.text}")
                    st.stop()

            if source_mode == "Local folder" and folder_path:
                build_resp = api_request(
                    "POST",
                    "/build-index",
                    json={"source_type": "local", "folder_path": folder_path},
                )
                if build_resp.status_code != 200:
                    st.error(f"Index build failed: {build_resp.text}")
                    st.stop()

            if mode == "General QA":
                endpoint = f"{BASE_API_URL}/ask"
                payload = {"question": question}
            elif mode == "Code Review":
                endpoint = f"{BASE_API_URL}/productivity/review"
                payload = {"question": question}
            elif mode == "Test Generation":
                endpoint = f"{BASE_API_URL}/productivity/tests"
                payload = {"question": question}
            elif mode == "Security Scan":
                endpoint = f"{BASE_API_URL}/productivity/security"
            elif mode == "Weekly Summary":
                endpoint = f"{BASE_API_URL}/productivity/weekly-summary"

            with st.spinner("Analyzing repository and generating a response..."):
                try:
                    if payload is not None:
                        resp = api_request("POST", endpoint[len(BASE_API_URL):], json=payload)
                    else:
                        resp = api_request("GET", endpoint[len(BASE_API_URL):])

                    if resp.status_code == 200:
                        data = resp.json()
                        if mode == "Security Scan":
                            st.markdown("### 🛡️ Security scan results")
                            if data:
                                for issue in data:
                                    st.write(f"**{issue['file']}**: {issue['message']}")
                                    st.write(issue['snippet'])
                                    st.write("---")
                            else:
                                st.success("No security issues found by the static scan.")
                        elif mode == "Weekly Summary":
                            st.markdown("### 📅 Weekly Engineering Summary")
                            st.write(data.get("answer", ""))
                            with st.expander("Summary details"):
                                st.write(data.get("summary", ""))
                        else:
                            st.markdown("### 💬 Result")
                            st.write(data.get("answer", ""))
                            if data.get("context"):
                                with st.expander("Context used for answer"):
                                    st.write(data.get("context", ""))
                            if data.get("intent"):
                                st.info(f"Intent: {data.get('intent')} - {data.get('description')}")
                    else:
                        st.error(f"API error: {resp.status_code} - {resp.text}")
                except Exception as e:
                    st.error(f"Request failed: {e}")
