const API_BASE = import.meta.env.VITE_API_BASE || '/api';

export async function fetchHealth() {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) throw new Error(`Health check failed (${res.status})`);
  return res.json();
}

export async function fetchSources(role = 'employee', category = null) {
  const params = new URLSearchParams({ role });
  if (category && category !== 'all') params.set('category', category);
  const res = await fetch(`${API_BASE}/sources?${params.toString()}`);
  if (!res.ok) throw new Error(`Failed to fetch sources (${res.status})`);
  return res.json();
}

export async function askQuestion(payload) {
  const res = await fetch(`${API_BASE}/ask`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.detail || `Request failed (${res.status})`);
  }
  return data;
}

export async function uploadDocument({ file, role, category, version, effectiveDate, accessLevel, status }) {
  const form = new FormData();
  form.append('file', file);
  form.append('role', role);
  form.append('category', category);
  form.append('version', version);
  form.append('effective_date', effectiveDate);
  form.append('access_level', accessLevel);
  form.append('status', status);

  const res = await fetch(`${API_BASE}/upload`, {
    method: 'POST',
    body: form,
  });
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.detail || `Upload failed (${res.status})`);
  }
  return data;
}

export async function fetchMetrics() {
  const res = await fetch(`${API_BASE}/metrics`);
  if (!res.ok) throw new Error(`Failed to load metrics (${res.status})`);
  return res.json();
}

export async function testProviderConnection(config) {
  const res = await fetch(`${API_BASE}/providers/test`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(config),
  });
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.detail || `Provider test failed (${res.status})`);
  }
  return data;
}
