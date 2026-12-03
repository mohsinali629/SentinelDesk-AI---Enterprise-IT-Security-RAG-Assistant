import React from 'react';
import {
  ShieldCheck,
  Search,
  FileCheck2,
  KeyRound,
  ArrowRight,
  Database,
  Layers,
  Lock,
  Sparkles,
} from 'lucide-react';

const FEATURES = [
  {
    icon: Search,
    title: 'Hybrid RRF Retrieval',
    desc: 'Combines semantic Dense vector similarity with exact BM25 keyword search using Reciprocal Rank Fusion (RRF), configurable top-k, and relevance thresholds.',
  },
  {
    icon: FileCheck2,
    title: 'Chunk-Level Citations & Abstention',
    desc: 'Every claim is anchored to [C#] chunk IDs, source filenames, versions, and snippets. Automatically abstains when evidence is insufficient and rejects invented labels.',
  },
  {
    icon: Lock,
    title: 'Pre-Retrieval RBAC & Guardrails',
    desc: 'Enforces employee, it_staff, and security_admin access levels before retrieval or LLM context generation, plus prompt-injection detection.',
  },
  {
    icon: KeyRound,
    title: 'Multi-Provider BYOK Support',
    desc: 'Defaults to Azure OpenAI (gpt-4.1-mini), while letting you plug in and save your own API keys for Groq, OpenAI, Google Gemini, or Anthropic.',
  },
];

const PIPELINE_STEPS = [
  {
    step: '01',
    title: 'Multi-Format Ingestion',
    detail: '28+ IT & Security docs across PDF, DOCX, Markdown, and CSV loaded with metadata (source, category, version, effective_date, access_level, status).',
  },
  {
    step: '02',
    title: 'Incremental Vector + BM25 Index',
    detail: 'RecursiveCharacterTextSplitter (600/100) + Azure OpenAI embeddings persisted to disk with SHA-256 hash checks to reuse unchanged docs.',
  },
  {
    step: '03',
    title: 'Security & RBAC Gate',
    detail: 'Prompt-injection guardrails inspect the query, and unauthorized documents are filtered out before ranking.',
  },
  {
    step: '04',
    title: 'Dense + BM25 + RRF Fusion',
    detail: 'Top-k candidates are fused via Reciprocal Rank Fusion and gated by a minimum relevance threshold.',
  },
  {
    step: '05',
    title: 'Grounded RAG & Validation',
    detail: 'LangChain LCEL prompt generates cited answers, preferring active over deprecated versions and validating every [C#] label.',
  },
];

export default function HomePage({ health, onNavigate }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>
      {/* Hero Section */}
      <section
        className="card"
        style={{
          background: 'linear-gradient(135deg, rgba(30,41,59,0.95) 0%, rgba(15,23,42,0.98) 100%)',
          borderColor: 'rgba(59,130,246,0.35)',
          padding: '2.5rem',
        }}
      >
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.6rem', marginBottom: '1rem' }}>
          <span className="pill blue">
            <Sparkles size={13} /> Enterprise IT Support & Security Operations
          </span>
          <span className={`pill ${health?.vector_store_ready ? 'green' : 'amber'}`}>
            <Database size={13} />
            {health ? `${health.indexed_documents} Docs · ${health.indexed_chunks} Chunks Indexed` : 'Connecting to Backend...'}
          </span>
        </div>

        <h1 style={{ fontSize: '2.2rem', fontWeight: 800, letterSpacing: '-0.03em', marginBottom: '0.75rem' }}>
          SentinelDesk AI — Grounded Knowledge Assistant
        </h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: '1.03rem', maxWidth: '780px', marginBottom: '1.5rem' }}>
          An end-to-end Retrieval-Augmented Generation (RAG) system built for IT Helpdesk Engineers, SREs, and Security
          Operations teams. Query incident runbooks, IAM policies, cloud guardrails, and compliance SOPs with traceable
          chunk-level citations, role-based access control, and strict hallucination prevention.
        </p>

        <div style={{ display: 'flex', gap: '0.85rem', flexWrap: 'wrap' }}>
          <button className="btn primary" onClick={() => onNavigate('assistant')}>
            Launch Knowledge Assistant <ArrowRight size={16} />
          </button>
          <button className="btn" onClick={() => onNavigate('evaluation')}>
            View Evaluation Metrics
          </button>
          <button className="btn" onClick={() => onNavigate('about')}>
            Explore Tech Stack
          </button>
        </div>
      </section>

      {/* Key Features */}
      <section>
        <h2 style={{ fontSize: '1.3rem', marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <ShieldCheck size={20} color="#3b82f6" /> Core Capabilities
        </h2>
        <div className="grid-2">
          {FEATURES.map((f) => {
            const Icon = f.icon;
            return (
              <div key={f.title} className="card">
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem', marginBottom: '0.5rem' }}>
                  <div
                    style={{
                      width: 36,
                      height: 36,
                      borderRadius: 9,
                      background: 'var(--accent-glow)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      color: '#60a5fa',
                    }}
                  >
                    <Icon size={18} />
                  </div>
                  <h3 style={{ fontSize: '1.02rem' }}>{f.title}</h3>
                </div>
                <p style={{ fontSize: '0.9rem', color: 'var(--text-secondary)' }}>{f.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* How It Works */}
      <section className="card">
        <h2 style={{ fontSize: '1.3rem', marginBottom: '1.1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <Layers size={20} color="#8b5cf6" /> How the Advanced RAG Pipeline Works
        </h2>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))', gap: '1rem' }}>
          {PIPELINE_STEPS.map((s) => (
            <div
              key={s.step}
              style={{
                background: 'var(--bg-secondary)',
                border: '1px solid var(--border)',
                borderRadius: 10,
                padding: '1rem',
              }}
            >
              <span className="pill purple" style={{ marginBottom: '0.55rem' }}>
                Step {s.step}
              </span>
              <h4 style={{ fontSize: '0.96rem', marginBottom: '0.35rem' }}>{s.title}</h4>
              <p style={{ fontSize: '0.84rem', color: 'var(--text-secondary)' }}>{s.detail}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
