import React, { useEffect, useState } from 'react';
import { Shield, Home, MessageSquare, BarChart3, Info, KeyRound } from 'lucide-react';
import { fetchHealth } from './api';
import HomePage from './pages/HomePage';
import AssistantPage from './pages/AssistantPage';
import EvaluationPage from './pages/EvaluationPage';
import AboutPage from './pages/AboutPage';
import ProviderModal from './components/ProviderModal';

const STORAGE_KEY = 'sentineldesk_llm_config';

export default function App() {
  const [page, setPage] = useState('home');
  const [health, setHealth] = useState(null);
  const [providerModalOpen, setProviderModalOpen] = useState(false);
  const [llmConfig, setLlmConfig] = useState(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });

  useEffect(() => {
    fetchHealth().then(setHealth).catch(() => setHealth(null));
  }, []);

  const handleSaveProvider = (cfg) => {
    setLlmConfig(cfg);
    if (cfg) {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(cfg));
    } else {
      localStorage.removeItem(STORAGE_KEY);
    }
  };

  return (
    <div className="app-shell">
      <header className="navbar">
        <div className="brand" style={{ cursor: 'pointer' }} onClick={() => setPage('home')}>
          <div className="brand-icon">
            <Shield size={18} />
          </div>
          <span>SentinelDesk AI</span>
        </div>

        <nav className="nav-links">
          <button className={`nav-btn ${page === 'home' ? 'active' : ''}`} onClick={() => setPage('home')}>
            <Home size={15} /> Home
          </button>
          <button className={`nav-btn ${page === 'assistant' ? 'active' : ''}`} onClick={() => setPage('assistant')}>
            <MessageSquare size={15} /> Knowledge Assistant
          </button>
          <button className={`nav-btn ${page === 'evaluation' ? 'active' : ''}`} onClick={() => setPage('evaluation')}>
            <BarChart3 size={15} /> Evaluation
          </button>
          <button className={`nav-btn ${page === 'about' ? 'active' : ''}`} onClick={() => setPage('about')}>
            <Info size={15} /> About & Tech
          </button>
        </nav>

        <div className="nav-actions">
          <button className="btn" style={{ fontSize: '0.82rem', padding: '0.42rem 0.75rem' }} onClick={() => setProviderModalOpen(true)}>
            <KeyRound size={14} />
            {llmConfig?.api_key ? `${llmConfig.provider.toUpperCase()} (Custom)` : 'Azure OpenAI (Default)'}
          </button>
        </div>
      </header>

      <div className="container">
        {page === 'home' && <HomePage health={health} onNavigate={setPage} />}
        {page === 'assistant' && (
          <AssistantPage llmConfig={llmConfig} onOpenProviderModal={() => setProviderModalOpen(true)} />
        )}
        {page === 'evaluation' && <EvaluationPage />}
        {page === 'about' && <AboutPage />}
      </div>

      <ProviderModal
        isOpen={providerModalOpen}
        onClose={() => setProviderModalOpen(false)}
        llmConfig={llmConfig}
        onSave={handleSaveProvider}
      />
    </div>
  );
}
