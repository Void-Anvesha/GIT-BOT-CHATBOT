import os
import tkinter as tk
from tkinter import filedialog

import streamlit as st
import requests
from dotenv import load_dotenv

load_dotenv()
BASE_API_URL = os.getenv("API_URL", "http://localhost:8000")

st.title("GitHub Helper Chatbot 🤖")

if "selected_folder" not in st.session_state:
    st.session_state.selected_folder = ""


def browse_folder():
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    selected = filedialog.askdirectory(title="Select repository folder")
    root.destroy()
    if selected:
        st.session_state.selected_folder = selected


source_mode = st.radio("Choose repository source", ["Local folder", "GitHub repository URL"], horizontal=True)
repo_url = ""
folder_path = ""

if source_mode == "GitHub repository URL":
    repo_url = st.text_input("GitHub repository URL", placeholder="https://github.com/owner/repo")
else:
    st.caption("Choose a local folder to analyze")
    col1, col2 = st.columns([1, 1])
    with col1:
        if st.button("Browse folder"):
            browse_folder()
    with col2:
        if st.button("Clear selection"):
            st.session_state.selected_folder = ""

    if st.session_state.selected_folder:
        st.success(f"Selected folder: {st.session_state.selected_folder}")
        st.caption("This folder will be indexed before your question is answered.")
    else:
        st.info("No folder selected yet")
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
    question = st.text_input("Enter your question or request:")

if st.button("Run"):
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
            build_resp = requests.post(
                f"{BASE_API_URL}/build-index",
                json={"source_type": "github", "repo_url": repo_url},
            )
            if build_resp.status_code != 200:
                st.error(f"Index build failed: {build_resp.text}")
                st.stop()

        if source_mode == "Local folder" and folder_path:
            build_resp = requests.post(
                f"{BASE_API_URL}/build-index",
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

        with st.spinner("Working..."):
            try:
                if payload is not None:
                    resp = requests.post(endpoint, json=payload)
                else:
                    resp = requests.get(endpoint)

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
