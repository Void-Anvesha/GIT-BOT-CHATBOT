# 🤖 GitBot — Grounded Repo & Git/GitHub Assistant

<<<<<<< Updated upstream
GitBot is an AI assistant that helps developers, beginners, and professionals understand codebases and use Git/GitHub more effectively. Point it at a public GitHub repository (or upload a folder), and it indexes the code with retrieval-augmented generation (RAG) so you can ask grounded, context-aware questions about architecture, files, and flows — no hallucinated answers about code that doesn't exist. It also includes a dedicated Git/GitHub command-help chat for troubleshooting errors, merge conflicts, authentication issues, and everyday Git commands.
=======
This project is an AI-powered Git/GitHub assistant built with FastAPI, Streamlit, and retrieval-augmented generation (RAG). It helps developers ask questions about a repository, retrieve relevant code and documentation context, and receive grounded answers for tasks such as code review, test generation, security scanning, and architecture understanding.

## Project at a glance

This project demonstrates an end-to-end AI engineering workflow:
- ingesting repository content and documentation
- building a semantic index for retrieval
- routing user requests through intent-based logic
- generating answers with Gemini using the retrieved context
- presenting the experience through a simple interactive UI

## How it works

1. The user selects a local repository folder or provides a GitHub URL.
2. The backend indexes the repository and knowledge base content.
3. A semantic search step finds the most relevant chunks for the user question.
4. Gemini generates a grounded answer using that context.
5. The Streamlit app displays the answer, retrieved context, and tool-specific results.

## Interview talking points

- This project combines retrieval systems, LLMs, APIs, and UI development into one practical product.
- It shows how AI can be applied to real developer productivity use cases.
- The architecture is modular, with separate components for indexing, retrieval, routing, and product features.
- The same idea also fits modern AI workflows where tools like ChatGPT or Claude can analyze uploaded project files to explain code, review structure, and accelerate onboarding.
>>>>>>> Stashed changes

---

## 🌟 Features

- **📂 Repo Analysis (RAG-based)** — Paste a GitHub repo link or upload a folder, and GitBot indexes every file for retrieval-grounded Q&A.
- **💬 "Ask me anything about this repo"** — Explains architecture, locates files, summarizes flows, and answers code-specific questions using retrieved context instead of guesses.
- **🛠️ GitHub Command Help** — A separate assistant panel for Git/GitHub questions: commands, pull requests, authentication, merge conflicts. Paste an error message and get a direct fix.
- **🌓 Light/Dark Mode** — Clean, distraction-free interface that adapts to your preference.
- **📊 Live Indexing Status** — Recent repos show real-time status (`INDEXING` → `READY`) with file counts as GitBot builds its file tree and knowledge base.
- **🗂️ File Tree Explorer** — Browse the analyzed repo's folder structure directly in the sidebar while you chat.
- **⚡ Multi-Repo History** — Keep a list of recently analyzed repositories and jump back into any of them instantly.

---

## 📸 Screenshots

**Landing page — analyze a repo via GitHub link or folder upload**
<img width="1912" height="887" alt="image" src="https://github.com/user-attachments/assets/0df63b8f-b176-4693-b8f1-7ddc547ceaea" />


**Indexing a repository in progress**
<img width="1907" height="887" alt="image" src="https://github.com/user-attachments/assets/43ebeebd-4832-44cc-9f1a-76baba486443" />



**Ready to chat — file tree + grounded Q&A once indexing completes**
<img width="1910" height="915" alt="image" src="https://github.com/user-attachments/assets/aecdf81b-e9d6-4de7-9269-7d7aaa92e6ee" />

---

## 🏗️ How It Works

```
User provides a GitHub repo URL or uploads a folder
              │
              ▼
   GitBot clones/reads the repository
              │
              ▼
   Files are chunked and indexed (RAG pipeline)
              │
              ▼
   Repo status updates: INDEXING → READY
              │
              ▼
User asks a question in natural language
              │
              ▼
Relevant chunks are retrieved from the index
              │
              ▼
Gemini generates a grounded, context-aware answer
              │
              ▼
     Answer + source context shown in chat
```

Separately, the **GitHub Command Help** panel sends Git/GitHub-specific questions (commands, errors, workflows) straight to the AI model for direct troubleshooting — no repo indexing required.

---

## 🧰 Tech Stack

- **Backend:** Python (`app.py`, `gemini_model.py`)
- **Frontend:** JavaScript (`gemini-chat.js`)
- **AI Model:** Google Gemini
- **Deployment config:** `render.yaml`
- **Storage:** SQLite (`sentiments.db` / instance data, depending on module)

> Repo language breakdown: ~55% Python, ~45% JavaScript.

---

## 🚀 Getting Started

### Prerequisites

- Python 3.8+
- A Google AI Studio (Gemini) API key — [get one here](https://makersuite.google.com/app/apikey)

### Installation

```bash
# Clone the repository
git clone https://github.com/Void-Anvesha/GITBOT-CHATBOT.git
cd GITBOT-CHATBOT

# Install dependencies
pip install -r requirements.txt
```

### Configuration

Create a `.env` file in the project root with your Gemini API key:

```
GEMINI_API_KEY=your_api_key_here
```

### Run the app

```bash
streamlit run app.py
```

Then open your browser at `http://localhost:8501`.

---

## 🗺️ Usage

1. **Analyze a repo** — Paste a public GitHub repo URL (`https://github.com/owner/repo`) or upload a local folder, then click **Analyze repository**.
2. **Wait for indexing** — Watch the status badge move from `INDEXING` to `READY` in the sidebar.
3. **Ask questions** — Use the chat box to ask things like:
   - "What does `app.py` do?"
   - "Where is the database connection configured?"
   - "Summarize the request flow for this app."
4. **Get Git/GitHub help anytime** — Use the separate command-help chat for things like:
   - "git push was rejected"
   - "How do I resolve a merge conflict?"
   - "How do I undo my last commit?"

---

## 📁 Project Structure

```
GITBOT-CHATBOT/
├── app.py               # Main application entry point
├── gemini_model.py       # Gemini model integration / RAG logic
├── gemini-chat.js        # Frontend chat interactions
├── render.yaml            # Deployment configuration
├── requirements.txt       # Python dependencies
├── screenshots/            # README preview images
└── README.md
```

---

## 🤝 Contributing

Contributions are welcome!

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/your-feature`)
3. Commit your changes (`git commit -m "Add your feature"`)
4. Push to the branch (`git push origin feature/your-feature`)
5. Open a pull request

---

## 📄 License

This project is open source and available under the [MIT License](LICENSE).

---

**Made with ❤️ for the GitHub community**
