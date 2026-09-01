from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional
from pathlib import Path
import tempfile
import shutil

from doc_loader import build_repo_tree, clone_public_repo

from gemini_model import ask_gemini, ask_github_help
from rag_index import query as vector_query
from rag_index import build_index as build_vector_index
from rag_index import INDEX_DIR
from agent import create_agent_response
from architecture import build_dependency_graph, summarize_dependency_graph
from intent_router import classify_intent
from doc_loader import list_index_sources
from productivity import review_code, generate_tests, weekly_engineering_summary, scan_security_issues

app = FastAPI(title="GitHub Helper RAG API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatMessage(BaseModel):
    role: str
    content: str


class AskRequest(BaseModel):
    question: str
    top_k: Optional[int] = 8
    history: list[ChatMessage] = Field(default_factory=list)


class BuildIndexRequest(BaseModel):
    source_type: str = "local"
    repo_url: Optional[str] = None
    folder_path: Optional[str] = None


class AskResponse(BaseModel):
    answer: str
    context: str
    intent: Optional[str] = None
    description: Optional[str] = None


class GitHubHelpResponse(BaseModel):
    answer: str


class BuildIndexResponse(BaseModel):
    documents_indexed: int
    file_count: int
    tree: list[dict]
    tree_truncated: bool = False


class UploadRepoResponse(BaseModel):
    documents_indexed: int
    repo_name: str
    file_count: int
    tree: list[dict]
    tree_truncated: bool = False


class AgentResponse(BaseModel):
    intent: str
    description: str
    context: str
    answer: str


@app.get("/", tags=["Health"])
def root():
    return {
        "status": "ok",
        "service": "GitHub Helper RAG API",
        "docs": "/docs",
        "frontend": "http://localhost:3000",
    }


class DependencyResponse(BaseModel):
    summary: str
    graph: dict


class SourcesResponse(BaseModel):
    sources: list[str]


class ProductivityResponse(BaseModel):
    context: str
    answer: str


class WeeklySummaryResponse(BaseModel):
    summary: str
    answer: str


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest):
    try:
        intent, description = classify_intent(request.question)
        if intent in {"workflow", "code_explain", "security"}:
            agent_result = create_agent_response(
                request.question,
                top_k=request.top_k,
                history=[item.model_dump() for item in request.history],
            )
            return AskResponse(
                answer=agent_result["answer"],
                context=agent_result["context"],
                intent=agent_result["intent"],
                description=agent_result["description"],
            )

        if not INDEX_DIR.exists():
            raise HTTPException(status_code=409, detail="No repository index is available. Index a repository before asking questions.")

        v_hits = vector_query(request.question, top_k=request.top_k)
        if v_hits:
            formatted = []
            for h in v_hits:
                path = str(h.get("id") or h.get("title", "Unknown file")).rsplit("::", 1)[0]
                formatted.append(
                    f'<repository_file path="{path}" title="{h["title"]}">\n'
                    f'{h.get("text", "")}\n'
                    "</repository_file>"
                )
            context = "\n\n".join(formatted)
        else:
            context = "No matching snippets were found in the indexed repository."

        # Give Gemini the same repository chunks selected above. Previously this
        # call performed a second lookup against the unrelated Git knowledge base.
        gemini_result = ask_gemini(
            request.question,
            context=context,
            history=[item.model_dump() for item in request.history],
        )
        if isinstance(gemini_result, dict):
            answer = gemini_result.get("answer", "No answer returned from Gemini.")
            context = context or gemini_result.get("sources", context)
        else:
            answer = str(gemini_result)

        return AskResponse(answer=answer, context=context, intent=intent, description=description)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/github-help", response_model=GitHubHelpResponse)
def github_help(request: AskRequest):
    try:
        return GitHubHelpResponse(answer=ask_github_help(request.question))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/build-index", response_model=BuildIndexResponse)
def build_index(request: BuildIndexRequest):
    repo_path = None
    try:
        if request.source_type == "github":
            if not request.repo_url:
                raise HTTPException(status_code=400, detail="A GitHub repository URL is required")
            repo_path = clone_public_repo(request.repo_url)
        elif request.source_type == "local" and request.folder_path:
            repo_path = Path(request.folder_path)
        elif request.source_type == "local":
            repo_path = Path(__file__).parent

        documents_indexed = build_vector_index(repo_path=repo_path)
        tree, file_count, tree_truncated = build_repo_tree(repo_path)
        return BuildIndexResponse(
            documents_indexed=documents_indexed,
            file_count=file_count,
            tree=tree,
            tree_truncated=tree_truncated,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if request.source_type == "github" and repo_path is not None:
            shutil.rmtree(repo_path.parent, ignore_errors=True)


@app.post("/upload-repo", response_model=UploadRepoResponse)
def upload_repo(files: List[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded")

    temp_dir = Path(tempfile.mkdtemp(prefix="uploaded_repo_"))
    try:
        for upload_file in files:
            relative_path = Path(upload_file.filename)
            target_path = temp_dir / relative_path
            target_path.parent.mkdir(parents=True, exist_ok=True)
            with target_path.open("wb") as f:
                f.write(upload_file.file.read())

        documents_indexed = build_vector_index(repo_path=temp_dir)
        tree, file_count, tree_truncated = build_repo_tree(temp_dir)
        return UploadRepoResponse(
            documents_indexed=documents_indexed,
            repo_name=temp_dir.name,
            file_count=file_count,
            tree=tree,
            tree_truncated=tree_truncated,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


@app.get("/dependency-graph", response_model=DependencyResponse)
def dependency_graph():
    try:
        graph = build_dependency_graph()
        summary = summarize_dependency_graph(graph)
        return DependencyResponse(summary=summary, graph=graph)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/sources", response_model=SourcesResponse)
def list_sources():
    try:
        sources = list_index_sources()
        return SourcesResponse(sources=sources)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/productivity/review", response_model=ProductivityResponse)
def productivity_review(request: AskRequest):
    try:
        result = review_code(request.question, top_k=request.top_k)
        return ProductivityResponse(context=result["context"], answer=result["answer"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/productivity/tests", response_model=ProductivityResponse)
def productivity_tests(request: AskRequest):
    try:
        result = generate_tests(request.question, top_k=request.top_k)
        return ProductivityResponse(context=result["context"], answer=result["answer"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/productivity/security", response_model=list[dict])
def productivity_security():
    try:
        result = scan_security_issues()
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/productivity/weekly-summary", response_model=WeeklySummaryResponse)
def productivity_weekly_summary():
    try:
        result = weekly_engineering_summary()
        return WeeklySummaryResponse(summary=result["summary"], answer=result["answer"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
