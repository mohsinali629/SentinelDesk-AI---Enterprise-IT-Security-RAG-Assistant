import React, { useEffect, useState } from 'react';
import { BarChart3, CheckCircle2, AlertCircle, RefreshCw } from 'lucide-react';
import { fetchMetrics } from '../api';

export default function EvaluationPage() {
  const [metricsData, setMetricsData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadMetrics = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchMetrics();
      setMetricsData(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadMetrics();
  }, []);

  if (loading) return <div className="card">Loading evaluation metrics...</div>;
  if (error) return <div className="card" style={{ color: 'var(--rose)' }}>Error: {error}</div>;

  const data = metricsData?.data;
  if (metricsData?.status !== 'ok' || !data?.hybrid_rag_metrics) {
    return (
      <div className="card">
        <h2>Evaluation Not Yet Run</h2>
        <p style={{ color: 'var(--text-secondary)', marginTop: '0.5rem' }}>
          Run <code>python backend/scripts/run_evaluation.py</code> to compute the 60-question benchmark metrics.
        </p>
      </div>
    );
  }

  const m = data.hybrid_rag_metrics;
  const kpis = [
    { label: 'Hit@1', val: `${(m.hit_at_1 * 100).toFixed(1)}%` },
    { label: 'Hit@3', val: `${(m.hit_at_3 * 100).toFixed(1)}%` },
    { label: 'MRR@3', val: m.mrr_at_3.toFixed(3) },
    { label: 'Answer Accuracy', val: `${(m.answer_accuracy * 100).toFixed(1)}%` },
    { label: 'Abstention Accuracy', val: `${(m.abstention_accuracy * 100).toFixed(1)}%` },
    { label: 'Citation Validity', val: `${(m.citation_validity * 100).toFixed(1)}%` },
    { label: 'Avg Latency', val: `${m.avg_latency_ms} ms` },
  ];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h1 style={{ fontSize: '1.6rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <BarChart3 size={24} color="#3b82f6" /> Evaluation & Benchmark Results
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
            Independent {data.total_questions}-question evaluation (20 Direct, 10 Paraphrased, 10 Multi-Chunk, 10 Unanswerable, 10 Security/RBAC).
          </p>
        </div>
        <button className="btn" onClick={loadMetrics}>
          <RefreshCw size={15} /> Refresh
        </button>
      </div>

      {/* 7 KPI Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: '0.9rem' }}>
        {kpis.map((k) => (
          <div key={k.label} className="card" style={{ padding: '1rem' }}>
            <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>{k.label}</div>
            <div style={{ fontSize: '1.55rem', fontWeight: 800, marginTop: '0.25rem', color: '#60a5fa' }}>{k.val}</div>
          </div>
        ))}
      </div>

      {/* Retrieval Comparison */}
      <div className="card">
        <h3 style={{ marginBottom: '0.9rem' }}>Retrieval Method Comparison (Dense vs BM25 vs Hybrid RRF)</h3>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Mode</th>
                <th>Queries</th>
                <th>Hit@1</th>
                <th>Hit@3</th>
                <th>MRR@3</th>
                <th>Avg Retrieval (ms)</th>
              </tr>
            </thead>
            <tbody>
              {(data.retrieval_comparison || []).map((r) => (
                <tr key={r.mode}>
                  <td>
                    <span className={`pill ${r.mode === 'hybrid' ? 'green' : 'blue'}`}>{r.mode.toUpperCase()}</span>
                  </td>
                  <td>{r.evaluated_queries}</td>
                  <td>{(r.hit_at_1 * 100).toFixed(1)}%</td>
                  <td>{(r.hit_at_3 * 100).toFixed(1)}%</td>
                  <td>{r.mrr_at_3.toFixed(3)}</td>
                  <td>{r.avg_retrieval_ms} ms</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Chunking Experiment */}
      {data.chunking_comparison && data.chunking_comparison.length > 0 && (
        <div className="card">
          <h3 style={{ marginBottom: '0.9rem' }}>Chunking Configuration Comparison (Config B Selected: 600 / 100)</h3>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Config</th>
                  <th>Chunk Size</th>
                  <th>Overlap</th>
                  <th>Total Chunks</th>
                  <th>Avg Chars</th>
                  <th>Hit@1</th>
                  <th>Hit@3</th>
                  <th>MRR@3</th>
                </tr>
              </thead>
              <tbody>
                {data.chunking_comparison.map((c) => (
                  <tr key={c.config}>
                    <td>
                      <strong>{c.config}</strong> {c.chunk_size === 600 && <span className="pill green">Selected</span>}
                    </td>
                    <td>{c.chunk_size}</td>
                    <td>{c.chunk_overlap}</td>
                    <td>{c.total_chunks}</td>
                    <td>{c.avg_chunk_chars}</td>
                    <td>{(c.hit_at_1 * 100).toFixed(1)}%</td>
                    <td>{(c.hit_at_3 * 100).toFixed(1)}%</td>
                    <td>{c.mrr_at_3.toFixed(3)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Failed Cases */}
      <div className="card">
        <h3 style={{ marginBottom: '0.75rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          {data.failed_cases_count === 0 ? <CheckCircle2 size={18} color="#10b981" /> : <AlertCircle size={18} color="#f59e0b" />}
          Failed Cases ({data.failed_cases_count})
        </h3>
        {data.failed_cases_count === 0 ? (
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>All 60 evaluation queries passed.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Type</th>
                  <th>Role</th>
                  <th>Question</th>
                  <th>Preview</th>
                </tr>
              </thead>
              <tbody>
                {data.failed_cases.map((fc) => (
                  <tr key={fc.id}>
                    <td>{fc.id}</td>
                    <td>{fc.type}</td>
                    <td>{fc.role}</td>
                    <td>{fc.question}</td>
                    <td style={{ color: 'var(--text-secondary)', fontSize: '0.82rem' }}>{fc.answer_preview}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
