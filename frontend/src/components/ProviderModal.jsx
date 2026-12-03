import React, { useState } from 'react';
import { KeyRound, CheckCircle2, AlertCircle, RotateCcw, Eye, EyeOff, X } from 'lucide-react';
import { testProviderConnection } from '../api';

const PROVIDER_MODELS = {
  azure: ['gpt-4.1-mini', 'gpt-4o-mini', 'gpt-4o'],
  groq: ['llama-3.3-70b-versatile', 'llama-3.1-8b-instant', 'mixtral-8x7b-32768', 'gemma2-9b-it'],
  openai: ['gpt-4o-mini', 'gpt-4o', 'gpt-4.1-mini'],
  gemini: ['gemini-2.5-flash', 'gemini-2.5-pro', 'gemini-2.0-flash'],
  anthropic: ['claude-3-5-sonnet-latest', 'claude-3-5-haiku-latest'],
};

export default function ProviderModal({ isOpen, onClose, llmConfig, onSave }) {
  const [provider, setProvider] = useState(llmConfig?.provider || 'azure');
  const [apiKey, setApiKey] = useState(llmConfig?.api_key || '');
  const [model, setModel] = useState(llmConfig?.model || 'gpt-4.1-mini');
  const [azureEndpoint, setAzureEndpoint] = useState(llmConfig?.azure_endpoint || '');
  const [showKey, setShowKey] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState(null);

  if (!isOpen) return null;

  const handleProviderChange = (nextProvider) => {
    setProvider(nextProvider);
    setModel(PROVIDER_MODELS[nextProvider]?.[0] || '');
    setTestResult(null);
  };

  const handleTest = async () => {
    setTesting(true);
    setTestResult(null);
    try {
      const payload = {
        provider,
        api_key: apiKey.trim() || null,
        model: model.trim() || null,
        azure_endpoint: provider === 'azure' && azureEndpoint.trim() ? azureEndpoint.trim() : null,
      };
      const res = await testProviderConnection(payload);
      setTestResult({ ok: true, message: `Connected to ${res.provider} (${res.model})` });
    } catch (err) {
      setTestResult({ ok: false, message: err.message });
    } finally {
      setTesting(false);
    }
  };

  const handleSave = () => {
    if (!apiKey.trim()) {
      onSave(null);
    } else {
      onSave({
        provider,
        api_key: apiKey.trim(),
        model: model.trim() || PROVIDER_MODELS[provider]?.[0],
        azure_endpoint: provider === 'azure' && azureEndpoint.trim() ? azureEndpoint.trim() : null,
      });
    }
    onClose();
  };

  const handleResetDefault = () => {
    setProvider('azure');
    setApiKey('');
    setModel('gpt-4.1-mini');
    setAzureEndpoint('');
    setTestResult(null);
    onSave(null);
    onClose();
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
            <KeyRound size={20} color="#60a5fa" />
            <h2 style={{ fontSize: '1.15rem' }}>LLM Provider & API Key Settings</h2>
          </div>
          <button className="btn" style={{ padding: '0.3rem 0.5rem' }} onClick={onClose}>
            <X size={16} />
          </button>
        </div>

        <p style={{ fontSize: '0.86rem', color: 'var(--text-secondary)', marginBottom: '1.1rem' }}>
          By default, SentinelDesk uses the server&apos;s <strong>Azure OpenAI</strong> configuration (<code>.env</code>).
          You can select another provider below and save your own API key in your browser&apos;s local storage.
        </p>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.9rem' }}>
          <div>
            <label style={{ display: 'block', fontSize: '0.82rem', color: 'var(--text-secondary)', marginBottom: '0.35rem' }}>
              Provider
            </label>
            <select value={provider} onChange={(e) => handleProviderChange(e.target.value)} style={{ width: '100%' }}>
              <option value="azure">Azure OpenAI (Default Server / Custom Key)</option>
              <option value="groq">Groq (Llama 3.3 / Mixtral / Gemma)</option>
              <option value="openai">OpenAI (GPT-4o / GPT-4.1)</option>
              <option value="gemini">Google Gemini (Gemini 2.5 Flash / Pro)</option>
              <option value="anthropic">Anthropic (Claude 3.5 Sonnet / Haiku)</option>
            </select>
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '0.82rem', color: 'var(--text-secondary)', marginBottom: '0.35rem' }}>
              Model Name
            </label>
            <input
              list="provider-model-presets"
              value={model}
              onChange={(e) => setModel(e.target.value)}
              placeholder="Select or type model ID"
              style={{ width: '100%' }}
            />
            <datalist id="provider-model-presets">
              {(PROVIDER_MODELS[provider] || []).map((m) => (
                <option key={m} value={m} />
              ))}
            </datalist>
          </div>

          {provider === 'azure' && (
            <div>
              <label style={{ display: 'block', fontSize: '0.82rem', color: 'var(--text-secondary)', marginBottom: '0.35rem' }}>
                Azure OpenAI Endpoint (optional — leave blank to use server .env)
              </label>
              <input
                type="text"
                value={azureEndpoint}
                onChange={(e) => setAzureEndpoint(e.target.value)}
                placeholder="https://your-resource.openai.azure.com/openai/v1"
                style={{ width: '100%' }}
              />
            </div>
          )}

          <div>
            <label style={{ display: 'block', fontSize: '0.82rem', color: 'var(--text-secondary)', marginBottom: '0.35rem' }}>
              Your API Key (leave blank to use default Azure OpenAI from .env)
            </label>
            <div style={{ display: 'flex', gap: '0.5rem' }}>
              <input
                type={showKey ? 'text' : 'password'}
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                placeholder={`Enter your ${provider.toUpperCase()} API key...`}
                style={{ flex: 1 }}
              />
              <button className="btn" type="button" onClick={() => setShowKey((s) => !s)} title="Toggle visibility">
                {showKey ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>
          </div>

          {testResult && (
            <div
              className={`pill ${testResult.ok ? 'green' : 'red'}`}
              style={{ padding: '0.55rem 0.8rem', borderRadius: '8px', justifyContent: 'flex-start' }}
            >
              {testResult.ok ? <CheckCircle2 size={16} /> : <AlertCircle size={16} />}
              <span>{testResult.message}</span>
            </div>
          )}

          <div style={{ display: 'flex', justifyContent: 'space-between', gap: '0.6rem', marginTop: '0.5rem', flexWrap: 'wrap' }}>
            <button className="btn" type="button" onClick={handleResetDefault}>
              <RotateCcw size={15} /> Reset to Default (.env)
            </button>
            <div style={{ display: 'flex', gap: '0.6rem' }}>
              <button className="btn" type="button" onClick={handleTest} disabled={testing}>
                {testing ? 'Testing...' : 'Test Connection'}
              </button>
              <button className="btn primary" type="button" onClick={handleSave}>
                Save & Use Provider
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
