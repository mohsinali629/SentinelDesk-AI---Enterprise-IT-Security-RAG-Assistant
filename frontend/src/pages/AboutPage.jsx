import React from 'react';
import { Cpu, Shield, AlertTriangle, Users, Layers } from 'lucide-react';

const TECH_STACK = [
  { name: 'LangChain Core & Splitters', role: 'LCEL RAG orchestration, Document schema, RecursiveCharacterTextSplitter (600/100)' },
  { name: 'FastAPI & Pydantic v2', role: 'Typed REST API (/health, /ask, /sources, /upload, /metrics) with request validation' },
  { name: 'Persistent Vector Store + NumPy', role: 'Disk-persisted normalized embeddings with SHA-256 hash manifest for incremental reuse' },
  { name: 'Rank-BM25 + RRF Fusion', role: 'Lexical keyword scoring combined with dense cosine similarity via Reciprocal Rank Fusion' },
  { name: 'Azure OpenAI (Default)', role: 'Default gpt-4.1-mini chat generation and text-embedding-3-small embeddings via .env' },
  { name: 'Multi-Provider BYOK', role: 'Runtime support for Groq, OpenAI, Google Gemini, Anthropic, and custom Azure keys' },
  { name: 'React 19 + Vite', role: 'Interactive SPA frontend with role switching, citation inspection, uploads, and analytics' },
  { name: 'PyPDF & OOXML / CSV Loaders', role: 'Multi-format document ingestion across PDF, DOCX, Markdown, and CSV' },
];

export default function AboutPage() {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      <div className="card">
        <h1 style={{ fontSize: '1.6rem', marginBottom: '0.5rem' }}>About SentinelDesk RAG</h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.95rem' }}>
          Built for Module 06 (Advanced RAG: Domain-Specific Knowledge Assistant), SentinelDesk addresses the challenge
          of querying fragmented Enterprise IT Support and Security Operations documentation reliably, securely, and
          with verifiable evidence.
        </p>
      </div>

      <div className="grid-2">
        <div className="card">
          <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.65rem' }}>
            <Users size={18} color="#60a5fa" /> Intended Users & Domain
          </h3>
          <ul style={{ paddingLeft: '1.2rem', color: 'var(--text-secondary)', fontSize: '0.9rem', display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
            <li><strong>Employees:</strong> Self-service access to VPN, Wi-Fi, MFA, phishing reporting, and software catalog SOPs.</li>
            <li><strong>IT Staff / SREs:</strong> Access to P1/P2 outage runbooks, PostgreSQL failover, firewall rules, and patching SLAs.</li>
            <li><strong>Security Admins (SOC):</strong> Restricted access to ransomware containment playbooks, PAM break-glass SOPs, and SIEM rules.</li>
          </ul>
        </div>

        <div className="card">
          <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.65rem' }}>
            <Shield size={18} color="#10b981" /> RBAC & Security Architecture
          </h3>
          <ul style={{ paddingLeft: '1.2rem', color: 'var(--text-secondary)', fontSize: '0.9rem', display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
            <li><strong>Pre-Retrieval Filtering:</strong> Unauthorized documents are excluded before dense/BM25 scoring—never hidden only in the UI.</li>
            <li><strong>Prompt-Injection Guardrails:</strong> Blocks instruction overrides, system-prompt extraction, and privilege escalation attempts.</li>
            <li><strong>Version Conflict Handling:</strong> Prefers <code>active</code> policies over <code>deprecated</code> v1.0 documents.</li>
          </ul>
        </div>
      </div>

      <div className="card">
        <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1rem' }}>
          <Cpu size={18} color="#a78bfa" /> Technologies Used
        </h3>
        <div className="grid-2">
          {TECH_STACK.map((t) => (
            <div
              key={t.name}
              style={{
                background: 'var(--bg-secondary)',
                border: '1px solid var(--border)',
                borderRadius: 9,
                padding: '0.85rem 1rem',
              }}
            >
              <div style={{ fontWeight: 700, fontSize: '0.94rem', marginBottom: '0.25rem' }}>{t.name}</div>
              <div style={{ fontSize: '0.84rem', color: 'var(--text-secondary)' }}>{t.role}</div>
            </div>
          ))}
        </div>
      </div>

      <div className="card" style={{ borderColor: 'rgba(245, 158, 11, 0.35)' }}>
        <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.65rem', color: 'var(--amber)' }}>
          <AlertTriangle size={18} /> Provider & System Limitations
        </h3>
        <ul style={{ paddingLeft: '1.2rem', color: 'var(--text-secondary)', fontSize: '0.9rem', display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
          <li><strong>Embedding Anchoring:</strong> Embeddings use the configured <code>text-embedding-3-small</code> model; switching chat LLM providers (e.g., Groq) does not require re-indexing, but requires the server embedding key for ingestion/dense search.</li>
          <li><strong>API Rate Limits & Latency:</strong> Cloud LLM providers (Azure OpenAI, Groq, Gemini, Anthropic) are subject to network latency and per-minute token quotas.</li>
          <li><strong>Automated Evaluation Scope:</strong> Keyword-based answer accuracy checks capture factual presence but do not replace human semantic grading; citation validity verifies label existence rather than full semantic entailment.</li>
        </ul>
      </div>
    </div>
  );
}
