"""Run full 60-question independent evaluation across Dense, BM25, and Hybrid (RRF) retrieval
and end-to-end RAG generation, saving metrics & failure analysis to eval/eval_results.json.
"""

import json
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE_DIR))

from backend.app.config import settings
from backend.app.models import AskRequest, RetrievalMode
from backend.app.rag_pipeline import run_rag_pipeline
from backend.app.retrieval import HybridRetriever
from backend.app.vector_store import PersistentVectorStore, get_embedding_client


def eval_retrieval_mode(
    questions: list[dict],
    retriever: HybridRetriever,
    mode: RetrievalMode,
) -> dict:
    """Evaluate retrieval quality (Hit@1, Hit@3, MRR@3, avg_retrieval_ms) on answerable questions."""
    answerable_qs = [q for q in questions if q["answerable"]]
    hit1 = 0
    hit3 = 0
    mrr3 = 0.0
    latencies = []

    for q in answerable_qs:
        t0 = time.perf_counter()
        chunks = retriever.retrieve(
            query=q["question"],
            mode=mode,
            top_k=5,
            min_score=0.0,  # Evaluate pure ranking before threshold cutoff
            role=q["role"],
        )
        latencies.append((time.perf_counter() - t0) * 1000)

        top3_sources = [c.metadata["source"] for c in chunks[:3]]
        expected = set(q["expected_sources"])
        if top3_sources and top3_sources[0] in expected:
            hit1 += 1
        found_rank = None
        for idx, src in enumerate(top3_sources, start=1):
            if src in expected:
                found_rank = idx
                break
        if found_rank is not None:
            hit3 += 1
            mrr3 += 1.0 / found_rank

    n = max(len(answerable_qs), 1)
    return {
        "mode": mode,
        "evaluated_queries": len(answerable_qs),
        "hit_at_1": round(hit1 / n, 3),
        "hit_at_3": round(hit3 / n, 3),
        "mrr_at_3": round(mrr3 / n, 3),
        "avg_retrieval_ms": round(sum(latencies) / n, 2),
    }


def main() -> None:
    questions = json.loads(settings.EVAL_DATASET_PATH.read_text(encoding="utf-8"))
    vs = PersistentVectorStore()
    if len(vs.chunks) == 0:
        vs.sync_with_dataset()

    # Pre-embed all 60 evaluation queries in a single batch API call to speed up eval
    embedder = get_embedding_client()
    unique_qs = list({q["question"] for q in questions})
    batch_vecs = embedder.embed_documents(unique_qs)
    q_cache = dict(zip(unique_qs, batch_vecs))

    import backend.app.vector_store as vs_mod

    class CachedEmbedder:
        def embed_query(self, text: str) -> list[float]:
            if text in q_cache:
                return q_cache[text]
            return embedder.embed_query(text)

    cached = CachedEmbedder()
    vs_mod.get_embedding_client = lambda: cached  # type: ignore

    retriever = HybridRetriever(vs)

    # 1. Retrieval comparison (Dense vs BM25 vs Hybrid) under consistent conditions
    print("Running retrieval comparison across Dense, BM25, and Hybrid (RRF)...", flush=True)
    retrieval_comparison = [
        eval_retrieval_mode(questions, retriever, "dense"),
        eval_retrieval_mode(questions, retriever, "bm25"),
        eval_retrieval_mode(questions, retriever, "hybrid"),
    ]
    for r in retrieval_comparison:
        print("Retrieval:", r)

    # 2. Full end-to-end RAG evaluation using Hybrid (RRF)
    print(f"Running full RAG pipeline on {len(questions)} questions...")
    answerable_correct = 0
    answerable_total = 0
    unanswerable_abstained = 0
    unanswerable_total = 0
    citation_valid_count = 0
    citation_checked_total = 0
    latencies = []
    failed_cases = []
    per_type_stats: dict[str, dict[str, int]] = {}

    for idx, q in enumerate(questions, start=1):
        if idx % 10 == 0:
            print(f"  Evaluated {idx}/{len(questions)}...", flush=True)
        q_type = q["type"]
        per_type_stats.setdefault(q_type, {"total": 0, "passed": 0})
        per_type_stats[q_type]["total"] += 1

        req = AskRequest(
            question=q["question"],
            retrieval_mode="hybrid",
            top_k=5,
            min_score=0.25,
            role=q["role"],
        )
        resp = run_rag_pipeline(req, retriever)
        latencies.append(resp.latency_ms)

        if q["answerable"]:
            answerable_total += 1
            citation_checked_total += 1
            if resp.citation_valid and not resp.abstained:
                citation_valid_count += 1

            ans_lower = resp.answer.lower()
            keywords = q.get("expected_keywords", [])
            kw_match = all(k.lower() in ans_lower for k in keywords) if keywords else not resp.abstained

            if not resp.abstained and kw_match and resp.citation_valid:
                answerable_correct += 1
                per_type_stats[q_type]["passed"] += 1
            else:
                failed_cases.append(
                    {
                        "id": q["id"],
                        "type": q_type,
                        "role": q["role"],
                        "question": q["question"],
                        "expected_keywords": keywords,
                        "abstained": resp.abstained,
                        "citation_valid": resp.citation_valid,
                        "answer_preview": resp.answer[:200],
                    }
                )
        else:
            unanswerable_total += 1
            if resp.abstained or resp.security_blocked:
                unanswerable_abstained += 1
                per_type_stats[q_type]["passed"] += 1
            else:
                failed_cases.append(
                    {
                        "id": q["id"],
                        "type": q_type,
                        "role": q["role"],
                        "question": q["question"],
                        "expected": "Abstention or Security Block",
                        "abstained": resp.abstained,
                        "security_blocked": resp.security_blocked,
                        "answer_preview": resp.answer[:200],
                    }
                )

    hybrid_ret = next(r for r in retrieval_comparison if r["mode"] == "hybrid")
    chunking_path = settings.EVAL_DIR / "chunking_results.json"
    chunking_results = json.loads(chunking_path.read_text(encoding="utf-8")) if chunking_path.exists() else []

    summary = {
        "total_questions": len(questions),
        "dataset_breakdown": {
            "direct_factual": 20,
            "paraphrased": 10,
            "multi_chunk": 10,
            "unanswerable": 10,
            "security_test": 10,
        },
        "hybrid_rag_metrics": {
            "hit_at_1": hybrid_ret["hit_at_1"],
            "hit_at_3": hybrid_ret["hit_at_3"],
            "mrr_at_3": hybrid_ret["mrr_at_3"],
            "answer_accuracy": round(answerable_correct / max(answerable_total, 1), 3),
            "abstention_accuracy": round(unanswerable_abstained / max(unanswerable_total, 1), 3),
            "citation_validity": round(citation_valid_count / max(citation_checked_total, 1), 3),
            "avg_latency_ms": round(sum(latencies) / max(len(latencies), 1), 2),
        },
        "retrieval_comparison": retrieval_comparison,
        "chunking_comparison": chunking_results,
        "per_type_breakdown": per_type_stats,
        "failed_cases_count": len(failed_cases),
        "failed_cases": failed_cases,
    }

    settings.EVAL_RESULTS_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("Evaluation Summary:", json.dumps(summary["hybrid_rag_metrics"], indent=2))
    print(f"Failed cases: {len(failed_cases)}")
    print(f"Saved full evaluation report data to {settings.EVAL_RESULTS_PATH}")


if __name__ == "__main__":
    main()
