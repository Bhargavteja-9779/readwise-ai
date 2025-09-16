export const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000';

export async function apiUpload(file) {
  const fd = new FormData();
  fd.append('file', file);
  const r = await fetch(`${API_BASE}/api/upload`, { method: 'POST', body: fd });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function apiTransform(doc_id, { syllables=false, bionic=false } = {}) {
  const fd = new FormData();
  fd.append('doc_id', doc_id);
  fd.append('syllables', syllables);
  fd.append('bionic', bionic);
  const r = await fetch(`${API_BASE}/api/transform`, { method: 'POST', body: fd });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function apiTTS(doc_id, { rate=null, voice_name=null, sample=false } = {}) {
  const fd = new FormData();
  fd.append('doc_id', doc_id);
  if (rate !== null) fd.append('rate', rate);
  if (voice_name) fd.append('voice_name', voice_name);
  fd.append('sample', sample);
  const r = await fetch(`${API_BASE}/api/tts`, { method: 'POST', body: fd });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function apiSummarize(doc_id, sentences=5) {
  const fd = new FormData();
  fd.append('doc_id', doc_id);
  fd.append('sentences', sentences);
  const r = await fetch(`${API_BASE}/api/summarize`, { method: 'POST', body: fd });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function apiReadability(doc_id) {
  const fd = new FormData();
  fd.append('doc_id', doc_id);
  const r = await fetch(`${API_BASE}/api/readability`, { method: 'POST', body: fd });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}
