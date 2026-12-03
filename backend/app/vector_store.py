"""Persistent vector store with Azure OpenAI / OpenAI embeddings and SHA-256 incremental indexing."""

import json
from pathlib import Path
from typing import Any, Optional

import numpy as np
from openai import OpenAI

from backend.app.config import settings
from backend.app.ingestion import chunk_documents, load_all_documents, sha256_file


class EmbeddingClient:
    """Thin wrapper over OpenAI / Azure OpenAI v1 embeddings API."""

    def __init__(self, client: OpenAI, model: str):
        self.client = client
        self.model = model

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        # Batch in groups of 64 for reliability
        all_vectors: list[list[float]] = []
        for i in range(0, len(texts), 64):
            batch = texts[i : i + 64]
            resp = self.client.embeddings.create(model=self.model, input=batch)
            all_vectors.extend([item.embedding for item in resp.data])
        return all_vectors

    def embed_query(self, text: str) -> list[float]:
        resp = self.client.embeddings.create(model=self.model, input=[text])
        return resp.data[0].embedding


def get_embedding_client() -> EmbeddingClient:
    """Create the embedding client using Azure OpenAI (v1 endpoint) or OpenAI fallback."""
    if settings.AZURE_OPENAI_API_KEY and settings.AZURE_OPENAI_ENDPOINT:
        client = OpenAI(
            api_key=settings.AZURE_OPENAI_API_KEY,
            base_url=settings.AZURE_OPENAI_ENDPOINT.rstrip("/"),
        )
        return EmbeddingClient(client=client, model=settings.EMBED_MODEL)
    if settings.OPENAI_API_KEY:
        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        return EmbeddingClient(client=client, model=settings.EMBED_MODEL)
    raise RuntimeError("No embedding API key configured. Set AZURE_OPENAI_API_KEY or OPENAI_API_KEY in .env.")


class PersistentVectorStore:
    """Disk-persisted vector index with normalized cosine similarity and incremental hash reuse."""

    def __init__(self, store_dir: Path | None = None, manifest_path: Path | None = None):
        self.store_dir = store_dir or settings.VECTOR_STORE_DIR
        self.manifest_path = manifest_path or settings.MANIFEST_PATH
        self.embeddings_file = self.store_dir / "embeddings.npy"
        self.chunks_file = self.store_dir / "chunks.json"

        self.chunks: list[dict[str, Any]] = []
        self.embeddings: Optional[np.ndarray] = None
        self.manifest: dict[str, dict[str, Any]] = {}
        self._load_from_disk()

    def _load_from_disk(self) -> None:
        if self.chunks_file.exists() and self.embeddings_file.exists():
            self.chunks = json.loads(self.chunks_file.read_text(encoding="utf-8"))
            self.embeddings = np.load(self.embeddings_file)
        if self.manifest_path.exists():
            self.manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))

    def _save_to_disk(self) -> None:
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.manifest_path.parent.mkdir(parents=True, exist_ok=True)
        self.chunks_file.write_text(json.dumps(self.chunks, indent=2), encoding="utf-8")
        if self.embeddings is not None:
            np.save(self.embeddings_file, self.embeddings)
        else:
            np.save(self.embeddings_file, np.zeros((0, 1536), dtype=np.float32))
        self.manifest_path.write_text(json.dumps(self.manifest, indent=2), encoding="utf-8")

    @staticmethod
    def _normalize(vectors: np.ndarray) -> np.ndarray:
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1.0, norms)
        return (vectors / norms).astype(np.float32)

    def sync_with_dataset(
        self,
        chunk_size: int = settings.DEFAULT_CHUNK_SIZE,
        chunk_overlap: int = settings.DEFAULT_CHUNK_OVERLAP,
    ) -> dict[str, Any]:
        """Incrementally index new/modified documents while reusing embeddings for unchanged files."""
        all_docs = load_all_documents()
        docs_by_source = {d.metadata["source"]: d for d in all_docs}

        # Check if chunking params changed; if so, force full rebuild
        params_key = f"{chunk_size}:{chunk_overlap}"
        prev_params = self.manifest.get("__meta__", {}).get("chunk_params")
        force_rebuild = prev_params != params_key

        if force_rebuild:
            reused_sources: set[str] = set()
            kept_chunks: list[dict[str, Any]] = []
            kept_indices: list[int] = []
        else:
            reused_sources = {
                src
                for src, doc in docs_by_source.items()
                if src in self.manifest and self.manifest[src].get("file_hash") == doc.metadata["file_hash"]
            }
            kept_chunks = []
            kept_indices = []
            for idx, ch in enumerate(self.chunks):
                if ch["metadata"].get("source") in reused_sources:
                    kept_chunks.append(ch)
                    kept_indices.append(idx)

        kept_embeddings = (
            self.embeddings[kept_indices]
            if (self.embeddings is not None and len(kept_indices) > 0)
            else None
        )

        # Embed only new or changed documents
        docs_to_embed = [doc for src, doc in docs_by_source.items() if src not in reused_sources]
        new_chunks_docs = chunk_documents(docs_to_embed, chunk_size=chunk_size, chunk_overlap=chunk_overlap)

        new_chunk_records: list[dict[str, Any]] = []
        new_embeddings: Optional[np.ndarray] = None

        if new_chunks_docs:
            embedder = get_embedding_client()
            texts = [c.page_content for c in new_chunks_docs]
            vectors = embedder.embed_documents(texts)
            new_embeddings = self._normalize(np.array(vectors, dtype=np.float32))
            for c in new_chunks_docs:
                new_chunk_records.append(
                    {
                        "chunk_id": c.metadata["chunk_id"],
                        "text": c.page_content,
                        "metadata": c.metadata,
                    }
                )

        self.chunks = kept_chunks + new_chunk_records
        if kept_embeddings is not None and new_embeddings is not None:
            self.embeddings = np.vstack([kept_embeddings, new_embeddings])
        elif kept_embeddings is not None:
            self.embeddings = kept_embeddings
        elif new_embeddings is not None:
            self.embeddings = new_embeddings
        else:
            self.embeddings = np.zeros((0, 1536), dtype=np.float32)

        # Update manifest
        new_manifest: dict[str, dict[str, Any]] = {
            "__meta__": {"chunk_params": params_key, "embed_model": settings.EMBED_MODEL}
        }
        for src, doc in docs_by_source.items():
            src_chunks = [c for c in self.chunks if c["metadata"].get("source") == src]
            new_manifest[src] = {
                "file_hash": doc.metadata["file_hash"],
                "chunk_count": len(src_chunks),
                "category": doc.metadata["category"],
                "access_level": doc.metadata["access_level"],
                "version": doc.metadata["version"],
                "status": doc.metadata["status"],
            }
        self.manifest = new_manifest
        self._save_to_disk()

        return {
            "total_documents": len(docs_by_source),
            "reused_documents": len(reused_sources),
            "newly_embedded_documents": len(docs_to_embed),
            "total_chunks": len(self.chunks),
            "newly_embedded_chunks": len(new_chunk_records),
        }

    def add_single_file(self, file_path: Path, meta: dict[str, Any]) -> dict[str, Any]:
        """Incrementally index a single uploaded document if its hash is new or changed."""
        from backend.app.ingestion import load_single_document

        file_hash = sha256_file(file_path)
        source = file_path.name
        if source in self.manifest and self.manifest[source].get("file_hash") == file_hash:
            return {
                "filename": source,
                "chunks_added": 0,
                "skipped_unchanged": True,
            }

        # Remove old chunks for this source if updating
        keep_indices = [i for i, ch in enumerate(self.chunks) if ch["metadata"].get("source") != source]
        self.chunks = [self.chunks[i] for i in keep_indices]
        if self.embeddings is not None and len(self.embeddings) > 0:
            self.embeddings = self.embeddings[keep_indices] if keep_indices else None

        doc = load_single_document(file_path, meta)
        chunk_docs = chunk_documents([doc])

        embedder = get_embedding_client()
        vectors = embedder.embed_documents([c.page_content for c in chunk_docs])
        new_embs = self._normalize(np.array(vectors, dtype=np.float32))
        new_records = [
            {"chunk_id": c.metadata["chunk_id"], "text": c.page_content, "metadata": c.metadata}
            for c in chunk_docs
        ]

        self.chunks.extend(new_records)
        self.embeddings = new_embs if self.embeddings is None else np.vstack([self.embeddings, new_embs])
        self.manifest[source] = {
            "file_hash": file_hash,
            "chunk_count": len(new_records),
            "category": doc.metadata["category"],
            "access_level": doc.metadata["access_level"],
            "version": doc.metadata["version"],
            "status": doc.metadata["status"],
        }
        self._save_to_disk()
        return {
            "filename": source,
            "chunks_added": len(new_records),
            "skipped_unchanged": False,
        }

    def similarity_search(
        self,
        query: str,
        top_k: int = 5,
        allowed_indices: Optional[list[int]] = None,
    ) -> list[tuple[int, float]]:
        """Return (chunk_index, cosine_similarity) pairs sorted descending."""
        if self.embeddings is None or len(self.chunks) == 0:
            return []

        embedder = get_embedding_client()
        q_vec = np.array(embedder.embed_query(query), dtype=np.float32)
        norm = np.linalg.norm(q_vec)
        if norm > 0:
            q_vec = q_vec / norm

        if allowed_indices is not None:
            if not allowed_indices:
                return []
            sub_embs = self.embeddings[allowed_indices]
            scores = sub_embs @ q_vec
            ranked_local = np.argsort(-scores)[:top_k]
            return [(allowed_indices[int(i)], float(scores[int(i)])) for i in ranked_local]

        scores = self.embeddings @ q_vec
        ranked = np.argsort(-scores)[:top_k]
        return [(int(i), float(scores[int(i)])) for i in ranked]
