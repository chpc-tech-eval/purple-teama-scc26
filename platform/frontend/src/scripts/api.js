// Tiny same-origin API client. The session cookie is HttpOnly, so no token ever lives in JS.
export async function api(path, { method = 'GET', body } = {}) {
  const res = await fetch(`/api${path}`, {
    method,
    credentials: 'same-origin',
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (res.status === 204) return { ok: true, status: 204, data: null };
  let data = null;
  try { data = await res.json(); } catch { /* non-JSON error body */ }
  return { ok: res.ok, status: res.status, data };
}

// FastAPI returns {detail: "text"} or {detail: [{msg}, ...]}; show something readable.
export function errorText(r) {
  const d = r.data && r.data.detail;
  if (typeof d === 'string') return d;
  if (Array.isArray(d) && d[0] && d[0].msg) return d[0].msg.replace(/^Value error, /, '');
  return `Request failed (${r.status})`;
}
