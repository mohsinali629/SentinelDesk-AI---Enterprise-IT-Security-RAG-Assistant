"""FastAPI backend for SentinelDesk RAG — Enterprise IT Support & Security Operations Knowledge Assistant."""

import json
import shutil
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from backend.app.config import settings
from backend.app.ingestion import load_metadata_manifest, save_metadata_manifest
from backend.app.models import (
    AskRequest,
    AskResponse,
    CustomLLMConfig,
    HealthResponse,
    MetricsResponse,
    RoleType,
    SourceDocumentInfo,
    SourcesResponse,
    UploadResponse,
)
from backend.app.rag_pipeline import _invoke_provider_llm, _resolve_llm_params, run_rag_pipeline
from backend.app.retrieval import HybridRetriever
from backend.app.security import can_upload_documents, is_access_allowed
from backend.app.vector_store import PersistentVectorStore


vector_store: Optional[PersistentVectorStore] = None
retriever: Optional[HybridRetriever] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global vector_store, retriever
    vector_store = PersistentVectorStore()
    if settings.DATASET_DIR.exists() and len(vector_store.chunks) == 0:
        vector_store.sync_with_dataset()
    retriever = HybridRetriever(vector_store)
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="End-to-end Advanced RAG API with Hybrid RRF retrieval, RBAC, citation validation, and multi-provider LLM support.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Return application health, default provider info, and vector store status."""
    doc_count = len([k for k in (vector_store.manifest if vector_store else {}) if k != "__meta__"])
    chunk_count = len(vector_store.chunks) if vector_store else 0
    return HealthResponse(
        status="healthy",
        version=settings.VERSION,
        default_provider=settings.LLM_PROVIDER,
        default_chat_model=settings.CHAT_MODEL,
        default_embed_model=settings.EMBED_MODEL,
        indexed_documents=doc_count,
        indexed_chunks=chunk_count,
        vector_store_ready=chunk_count > 0,
    )


@app.post("/ask", response_model=AskResponse)
def ask_question(request: AskRequest) -> AskResponse:
    """Answer a user question using RBAC-filtered retrieval and citation-validated RAG."""
    if retriever is None:
        raise HTTPException(status_code=503, detail="Retriever is not initialized.")
    try:
        return run_rag_pipeline(request, retriever)
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"RAG pipeline error: {str(exc)}") from exc


@app.get("/sources", response_model=SourcesResponse)
def list_sources(
    role: RoleType = Query(default="employee"),
    category: Optional[str] = Query(default=None),
) -> SourcesResponse:
    """List authorized documents for the given user role."""
    meta_map = load_metadata_manifest()
    manifest = vector_store.manifest if vector_store else {}

    authorized: list[SourceDocumentInfo] = []
    for source, meta in sorted(meta_map.items()):
        access_level = meta.get("access_level", "employee")
        if not is_access_allowed(role, access_level):
            continue
        if category and category != "all" and meta.get("category") != category:
            continue
        chunk_count = manifest.get(source, {}).get("chunk_count", 0)
        authorized.append(
            SourceDocumentInfo(
                source=source,
                title=meta.get("title"),
                category=meta.get("category", "general"),
                version=str(meta.get("version", "1.0")),
                effective_date=str(meta.get("effective_date", "")),
                access_level=access_level,
                status=meta.get("status", "active"),
                format=meta.get("format", Path(source).suffix.lstrip(".")),
                chunk_count=chunk_count,
            )
        )

    return SourcesResponse(
        role=role,
        total_authorized=len(authorized),
        sources=authorized,
    )


@app.post("/upload", response_model=UploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    role: RoleType = Form(default="employee"),
    category: str = Form(default="helpdesk_sop"),
    version: str = Form(default="1.0"),
    effective_date: str = Form(default="2026-02-15"),
    access_level: RoleType = Form(default="employee"),
    status: str = Form(default="active"),
) -> UploadResponse:
    """Upload and incrementally index a new document (authorized roles only)."""
    if not can_upload_documents(role):
        raise HTTPException(
            status_code=403,
            detail=f"Role '{role}' is not authorized to upload documents. Requires 'it_staff' or 'security_admin'.",
        )

    if vector_store is None or retriever is None:
        raise HTTPException(status_code=503, detail="Vector store not initialized.")

    filename = Path(file.filename or "").name
    ext = Path(filename).suffix.lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{ext}'. Allowed: {sorted(settings.ALLOWED_EXTENSIONS)}",
        )

    settings.DATASET_DIR.mkdir(parents=True, exist_ok=True)
    dest_path = settings.DATASET_DIR / filename
    with open(dest_path, "wb") as out_f:
        shutil.copyfileobj(file.file, out_f)

    meta_map = load_metadata_manifest()
    doc_meta = {
        "source": filename,
        "title": Path(filename).stem.replace("_", " ").title(),
        "category": category,
        "version": version,
        "effective_date": effective_date,
        "access_level": access_level,
        "status": status,
        "format": ext.lstrip("."),
    }
    meta_map[filename] = doc_meta
    save_metadata_manifest(meta_map)

    try:
        result = vector_store.add_single_file(dest_path, doc_meta)
        retriever._rebuild_bm25_if_needed()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Indexing failed: {str(exc)}") from exc

    return UploadResponse(
        filename=filename,
        status="indexed" if not result["skipped_unchanged"] else "unchanged",
        chunks_added=result["chunks_added"],
        skipped_unchanged=result["skipped_unchanged"],
        message=(
            f"Skipped re-embedding '{filename}' (file hash unchanged)."
            if result["skipped_unchanged"]
            else f"Successfully indexed '{filename}' ({result['chunks_added']} chunks)."
        ),
    )


@app.get("/metrics", response_model=MetricsResponse)
def get_metrics() -> MetricsResponse:
    """Return chunking comparison, retrieval comparison, and 60-question evaluation metrics."""
    if not settings.EVAL_RESULTS_PATH.exists():
        return MetricsResponse(
            status="not_evaluated",
            data={"message": "Evaluation has not been run yet. Run backend/scripts/run_evaluation.py."},
        )
    data = json.loads(settings.EVAL_RESULTS_PATH.read_text(encoding="utf-8"))
    return MetricsResponse(status="ok", data=data)


@app.post("/providers/test")
def test_provider_connection(config: CustomLLMConfig) -> dict:
    """Verify a user-supplied LLM provider API key and model."""
    try:
        provider, api_key, model, base_url = _resolve_llm_params(config)
        reply = _invoke_provider_llm(
            [{"role": "user", "content": "Reply with OK only."}],
            provider=provider,
            api_key=api_key,
            model=model,
            base_url=base_url,
        )
        return {"ok": True, "provider": provider, "model": model, "reply": reply[:50]}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Provider connection failed: {str(exc)}") from exc
