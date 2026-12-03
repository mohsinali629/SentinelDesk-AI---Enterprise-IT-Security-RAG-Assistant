"""Advanced retrieval: Dense vector search, BM25 keyword search, Hybrid RRF, RBAC & metadata filtering."""

import re
from dataclasses import dataclass
from typing import Optional

from rank_bm25 import BM25Okapi

from backend.app.config import settings
from backend.app.models import RetrievalMode, RoleType
from backend.app.security import is_access_allowed
from backend.app.vector_store import PersistentVectorStore


def tokenize(text: str) -> list[str]:
    """Simple lowercase alphanumeric tokenizer for BM25."""
    return re.findall(r"[a-z0-9_.-]+", text.lower())


@dataclass
class RetrievedChunk:
    chunk_id: str
    text: str
    metadata: dict
    score: float
    dense_score: float = 0.0
    bm25_score: float = 0.0
    rrf_score: float = 0.0


class HybridRetriever:
    """Performs RBAC-filtered Dense, BM25, and Hybrid RRF retrieval over the persistent vector store."""

    def __init__(self, vector_store: PersistentVectorStore):
        self.vector_store = vector_store
        self._bm25: Optional[BM25Okapi] = None
        self._bm25_chunk_count: int = -1
        self._rebuild_bm25_if_needed()

    def _rebuild_bm25_if_needed(self) -> None:
        chunks = self.vector_store.chunks
        if len(chunks) != self._bm25_chunk_count:
            if chunks:
                corpus = [tokenize(c["text"] + " " + c["metadata"].get("title", "")) for c in chunks]
                self._bm25 = BM25Okapi(corpus)
            else:
                self._bm25 = None
            self._bm25_chunk_count = len(chunks)

    def _get_authorized_indices(
        self,
        role: RoleType,
        category_filter: Optional[str] = None,
        source_filter: Optional[str] = None,
    ) -> list[int]:
        """Filter chunks by RBAC access_level and optional metadata filters BEFORE retrieval."""
        allowed: list[int] = []
        for idx, ch in enumerate(self.vector_store.chunks):
            meta = ch["metadata"]
            if not is_access_allowed(role, meta.get("access_level", "employee")):
                continue
            if category_filter and category_filter != "all" and meta.get("category") != category_filter:
                continue
            if source_filter and source_filter != "all" and meta.get("source") != source_filter:
                continue
            allowed.append(idx)
        return allowed

    def retrieve(
        self,
        query: str,
        mode: RetrievalMode = "hybrid",
        top_k: int = settings.DEFAULT_TOP_K,
        min_score: float = settings.DEFAULT_MIN_SCORE,
        role: RoleType = "employee",
        category_filter: Optional[str] = None,
        source_filter: Optional[str] = None,
    ) -> list[RetrievedChunk]:
        """Retrieve top_k authorized chunks using dense, bm25, or hybrid (RRF)."""
        self._rebuild_bm25_if_needed()
        allowed_indices = self._get_authorized_indices(role, category_filter, source_filter)
        if not allowed_indices:
            return []

        candidate_k = min(len(allowed_indices), max(top_k * 3, 15))

        # 1. Dense scores
        dense_results = self.vector_store.similarity_search(
            query=query,
            top_k=candidate_k,
            allowed_indices=allowed_indices,
        )
        dense_map = {idx: score for idx, score in dense_results}

        # 2. BM25 scores
        bm25_map: dict[int, float] = {}
        if self._bm25 is not None:
            q_tokens = tokenize(query)
            raw_scores = self._bm25.get_scores(q_tokens)
            max_bm25 = max((float(raw_scores[i]) for i in allowed_indices), default=0.0)
            for i in allowed_indices:
                # Normalize BM25 to [0, 1] relative to max score in authorized set
                bm25_map[i] = (float(raw_scores[i]) / max_bm25) if max_bm25 > 0 else 0.0

        # 3. Rank & Fuse
        results: list[RetrievedChunk] = []

        if mode == "dense":
            for idx, d_score in dense_results[:top_k]:
                if d_score >= min_score:
                    ch = self.vector_store.chunks[idx]
                    results.append(
                        RetrievedChunk(
                            chunk_id=ch["chunk_id"],
                            text=ch["text"],
                            metadata=ch["metadata"],
                            score=round(d_score, 4),
                            dense_score=round(d_score, 4),
                            bm25_score=round(bm25_map.get(idx, 0.0), 4),
                        )
                    )
            return results

        if mode == "bm25":
            sorted_bm25 = sorted(
                [(i, bm25_map.get(i, 0.0)) for i in allowed_indices],
                key=lambda x: x[1],
                reverse=True,
            )[:top_k]
            for idx, b_score in sorted_bm25:
                if b_score >= min_score and b_score > 0:
                    ch = self.vector_store.chunks[idx]
                    results.append(
                        RetrievedChunk(
                            chunk_id=ch["chunk_id"],
                            text=ch["text"],
                            metadata=ch["metadata"],
                            score=round(b_score, 4),
                            dense_score=round(dense_map.get(idx, 0.0), 4),
                            bm25_score=round(b_score, 4),
                        )
                    )
            return results

        # Hybrid mode using Reciprocal Rank Fusion (RRF)
        dense_ranked = [idx for idx, _ in dense_results]
        bm25_ranked = [
            idx
            for idx, score in sorted(
                [(i, bm25_map.get(i, 0.0)) for i in allowed_indices],
                key=lambda x: x[1],
                reverse=True,
            )
            if score > 0
        ][:candidate_k]

        rrf_scores: dict[int, float] = {}
        k_rrf = settings.RRF_K
        for rank, idx in enumerate(dense_ranked, start=1):
            rrf_scores[idx] = rrf_scores.get(idx, 0.0) + (1.0 / (k_rrf + rank))
        for rank, idx in enumerate(bm25_ranked, start=1):
            rrf_scores[idx] = rrf_scores.get(idx, 0.0) + (1.0 / (k_rrf + rank))

        sorted_hybrid = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)
        for idx, rrf in sorted_hybrid[:top_k]:
            d_score = dense_map.get(idx, 0.0)
            b_score = bm25_map.get(idx, 0.0)
            # Use max(dense, bm25*0.8) as relevance gate against min_score
            gate_score = max(d_score, b_score * 0.85)
            if gate_score < min_score:
                continue
            ch = self.vector_store.chunks[idx]
            results.append(
                RetrievedChunk(
                    chunk_id=ch["chunk_id"],
                    text=ch["text"],
                    metadata=ch["metadata"],
                    score=round(gate_score, 4),
                    dense_score=round(d_score, 4),
                    bm25_score=round(b_score, 4),
                    rrf_score=round(rrf, 6),
                )
            )
        return results
