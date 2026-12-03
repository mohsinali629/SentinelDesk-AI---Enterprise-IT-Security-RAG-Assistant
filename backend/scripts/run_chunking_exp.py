"""Compare RecursiveCharacterTextSplitter configurations A (300/50), B (600/100), and C (1000/150)
on retrieval quality (Hit@1, Hit@3, MRR@3) and index statistics.
"""

import json
import sys
from pathlib import Path

import numpy as np

BASE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE_DIR))

from backend.app.config import settings
from backend.app.ingestion import chunk_documents, load_all_documents
from backend.app.vector_store import get_embedding_client


CONFIGS = [
    {"name": "Config A", "chunk_size": 300, "chunk_overlap": 50},
    {"name": "Config B", "chunk_size": 600, "chunk_overlap": 100},
    {"name": "Config C", "chunk_size": 1000, "chunk_overlap": 150},
]

# Development benchmark queries (kept separate from the 60-question independent eval set)
BENCHMARK_QUERIES = [
    {"query": "How quickly must an on-call SRE acknowledge a P1 Critical outage?", "expected_source": "ir_p1_critical_outage_runbook.pdf"},
    {"query": "What should SOC analysts do first when ransomware is detected on an endpoint?", "expected_source": "ir_ransomware_containment_playbook.docx"},
    {"query": "Where should employees forward suspicious phishing emails?", "expected_source": "ir_phishing_triage_sop.md"},
    {"query": "What is the minimum password length for legacy applications?", "expected_source": "ac_mfa_and_passwordless_policy_v2.docx"},
    {"query": "How long are Just-In-Time privileged elevation sessions allowed to run?", "expected_source": "ac_privileged_access_pam_sop.pdf"},
    {"query": "Which VPN client is approved for remote employees in 2026?", "expected_source": "nc_vpn_remote_access_v2.pdf"},
    {"query": "What are the four mandatory cloud resource tags?", "expected_source": "nc_aws_azure_cloud_guardrails.docx"},
    {"query": "What is the patching SLA for Critical CVSS 9.0+ vulnerabilities?", "expected_source": "sc_vulnerability_patching_sla.pdf"},
    {"query": "How long are unclaimed Secure Print jobs retained?", "expected_source": "hd_printer_and_wifi_troubleshooting.md"},
    {"query": "How fast must access be revoked for involuntary employee termination?", "expected_source": "ac_rbac_provisioning_guide.md"},
]


def evaluate_config(docs, embedder, query_vecs, cfg: dict) -> dict:
    chunks = chunk_documents(docs, chunk_size=cfg["chunk_size"], chunk_overlap=cfg["chunk_overlap"])
    texts = [c.page_content for c in chunks]
    vectors = np.array(embedder.embed_documents(texts), dtype=np.float32)
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    vectors = vectors / np.where(norms == 0, 1.0, norms)

    hit1 = 0
    hit3 = 0
    mrr3 = 0.0

    for item, q_vec in zip(BENCHMARK_QUERIES, query_vecs):
        scores = vectors @ q_vec
        top3_idx = np.argsort(-scores)[:3]
        top3_sources = [chunks[int(i)].metadata["source"] for i in top3_idx]
        expected = item["expected_source"]

        if top3_sources[0] == expected:
            hit1 += 1
        if expected in top3_sources:
            hit3 += 1
            rank = top3_sources.index(expected) + 1
            mrr3 += 1.0 / rank

    n = len(BENCHMARK_QUERIES)
    avg_len = round(sum(len(c.page_content) for c in chunks) / max(len(chunks), 1), 1)
    return {
        "config": cfg["name"],
        "chunk_size": cfg["chunk_size"],
        "chunk_overlap": cfg["chunk_overlap"],
        "total_chunks": len(chunks),
        "avg_chunk_chars": avg_len,
        "hit_at_1": round(hit1 / n, 3),
        "hit_at_3": round(hit3 / n, 3),
        "mrr_at_3": round(mrr3 / n, 3),
    }


def main() -> None:
    docs = load_all_documents()
    embedder = get_embedding_client()
    q_vecs = np.array(embedder.embed_documents([q["query"] for q in BENCHMARK_QUERIES]), dtype=np.float32)
    q_norms = np.linalg.norm(q_vecs, axis=1, keepdims=True)
    q_vecs = q_vecs / np.where(q_norms == 0, 1.0, q_norms)

    results = []
    for cfg in CONFIGS:
        res = evaluate_config(docs, embedder, q_vecs, cfg)
        results.append(res)
        print(res)

    out_path = settings.EVAL_DIR / "chunking_results.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Saved chunking experiment results to {out_path}")


if __name__ == "__main__":
    main()
