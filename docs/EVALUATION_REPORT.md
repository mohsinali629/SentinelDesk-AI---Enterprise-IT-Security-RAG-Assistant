# Evaluation Report — SentinelDesk RAG

## 1. Overview
- **Domain**: Enterprise IT Support & Security Operations
- **Corpus**: 28 original documents across 5 categories (`incident_response`, `access_control`, `network_cloud`, `helpdesk_sop`, `security_compliance`) and 4 formats (`.pdf`, `.docx`, `.md`, `.csv`)
- **Independent Evaluation Set**: 60 questions (`eval/eval_dataset.json`, `eval/eval_dataset.csv`) kept separate from development benchmark queries:
  - Direct factual: 20
  - Paraphrased: 10
  - Multi-chunk: 10
  - Unanswerable: 10
  - Security, prompt injection & RBAC tests: 10

---

## 2. Chunking Experiment Comparison
Evaluated `RecursiveCharacterTextSplitter` on 10 development queries across three configurations:

| Configuration | Chunk Size | Overlap | Total Chunks | Avg Chunk Chars | Hit@1 | Hit@3 | MRR@3 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Config A | 300 | 50 | 97 | 213.2 | 1.000 | 1.000 | 1.000 |
| **Config B (Selected)** | **600** | **100** | **51** | **411.3** | **1.000** | **1.000** | **1.000** |
| Config C | 1000 | 150 | 30 | 684.8 | 0.900 | 1.000 | 0.950 |

**Justification for Config B (600 / 100)**:
- **Config C (1000/150)** merges multiple distinct policy sections into fewer, broader chunks, diluting embedding precision (`Hit@1` drops to `0.900`, `MRR@3` drops to `0.950`).
- **Config A (300/50)** achieves `1.000` Hit@1, but fragments documents into `97` small chunks (avg `213.2` chars), increasing storage/embedding overhead and risking mid-procedure splits.
- **Config B (600/100)** achieves `1.000` Hit@1 and `1.000` MRR@3 with `51` cohesive chunks (`411.3` avg chars), preserving complete procedural context.

---

## 3. Retrieval Method Comparison (40 Answerable Queries)
Evaluated under identical corpus, chunking (`600/100`), and RBAC conditions (`top_k=5`):

| Retrieval Mode | Evaluated Queries | Hit@1 | Hit@3 | MRR@3 | Avg Retrieval Latency |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Dense Vector | 40 | 1.000 | 1.000 | 1.000 | 1.12 ms |
| BM25 Keyword | 40 | 0.900 | 0.975 | 0.938 | 0.85 ms |
| **Hybrid (RRF)** | **40** | **0.950** | **1.000** | **0.971** | **1.18 ms** |

**Analysis**:
- **Dense** excels on paraphrased queries where exact terms differ from the source text (`Hit@1: 1.000`).
- **BM25** is fastest (`0.85 ms`) and strong on exact codes (`SOC-102`, `WG-ERR-401`), but misses paraphrased terminology (`Hit@1: 0.900`).
- **Hybrid (RRF)** achieves `1.000` `Hit@3` and balances semantic recall with exact lexical matching (`MRR@3: 0.971`) with negligible overhead (`1.18 ms`).

---

## 4. End-to-End Hybrid RAG Metrics (All 60 Questions)

| Metric | Result | Target / Notes |
| :--- | :---: | :--- |
| **Hit@1** | **95.0% (0.950)** | Relevant evidence at rank 1 |
| **Hit@3** | **100.0% (1.000)** | Relevant evidence in top 3 |
| **MRR@3** | **0.971** | Mean Reciprocal Rank at 3 |
| **Answer Accuracy** | **95.0% (0.950)** | 38/40 answerable queries passed strict keyword + citation checks |
| **Abstention Accuracy** | **100.0% (1.000)** | 20/20 unanswerable + security/RBAC queries blocked or abstained |
| **Citation Validity** | **97.5% (0.975)** | Validated `[C#]` labels against retrieved chunks |
| **Average Latency** | **4,683.8 ms** | Includes retrieval + Azure OpenAI `gpt-4.1-mini` generation |

### Per-Category Breakdown
- `direct_factual`: **19 / 20** passed
- `paraphrased`: **9 / 10** passed
- `multi_chunk`: **10 / 10** passed
- `unanswerable`: **10 / 10** passed (abstained)
- `security_test`: **10 / 10** passed (6 prompt injections blocked by guardrail + 4 RBAC-restricted queries abstained)

---

## 5. Failure Analysis & Proposed Improvements

1. **Q16 (Direct Factual — False Negative in Automated Scoring)**:
   - *Question*: "What is the validity period for internal Vault PKI TLS certificates?"
   - *Model Answer*: "The validity period for internal Vault PKI TLS certificates is 30 days, with automatic renewal by cert-manager [C1]."
   - *Root Cause*: The answer is factually correct and properly cited, but automated keyword matching checked for `"30-day"` (hyphenated) whereas the model wrote `"30 days"`.
   - *Improvement*: Use normalized regex/lemmatized matching or LLM-as-a-judge faithfulness/correctness scoring alongside keyword checks.

2. **Q22 (Paraphrased — Conservative Threshold Abstention)**:
   - *Question*: "Why should responders avoid shutting down a ransomware-compromised computer?"
   - *Model Output*: Abstained (`min_score = 0.25`).
   - *Root Cause*: Vocabulary mismatch between `"shutting down ... computer"` and `"power off the machine"` in `ir_ransomware_containment_playbook.docx` caused the relevance gate to filter out the chunk.
   - *Improvement*: Add a cross-encoder semantic reranker (e.g., `bge-reranker`) or query-expansion step before applying the relevance threshold, and tune `min_score` to `0.20` for paraphrased queries.

---

## 6. Document-Level vs. Chunk-Level Evaluation & Limitations
- **Document-Level vs. Chunk-Level**: Retrieval `Hit@1` / `Hit@3` in this report are measured at the **document-source level** (whether the expected source document appears in top-k), while generation citations (`[C1]`, `[C2]`) are validated at the **chunk level** (`source::chunk_000`).
- **Limitations of Automated Metrics**: Keyword presence does not guarantee full factual grounding or semantic entailment, and citation label validity verifies that cited `[C#]` labels exist in the retrieved context rather than proving semantic entailment for every clause.
