// Thin fetch wrapper: same-origin cookies, JSON, timeouts, bilingual error messages.
import { getLang, t } from './i18n.js';
import { state, setState } from './store.js';

export class ApiError extends Error {
  constructor(status, detail) {
    const msg = typeof detail === 'object' && detail
      ? (getLang() === 'en' ? detail.message_en : detail.message_bn) || detail.message_en
      : (typeof detail === 'string' ? detail : '');
    super(msg || t('networkError'));
    this.status = status;
    this.code = detail?.code || 'error';
    this.fields = detail?.fields || [];
  }
}

export async function api(path, { method = 'GET', body, signal, timeout = 30000 } = {}) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeout);
  if (signal) signal.addEventListener('abort', () => ctrl.abort(), { once: true });
  let res;
  try {
    res = await fetch(path, {
      method,
      credentials: 'same-origin',
      headers: body !== undefined ? { 'Content-Type': 'application/json' } : {},
      body: body !== undefined ? JSON.stringify(body) : undefined,
      signal: ctrl.signal,
    });
  } catch (err) {
    clearTimeout(timer);
    if (signal?.aborted) throw err;
    throw new ApiError(0, null);
  }
  clearTimeout(timer);
  let data = null;
  const text = await res.text();
  try { data = text ? JSON.parse(text) : null; } catch { data = null; }
  if (!res.ok) {
    if (res.status === 401 && state.user && path !== '/api/auth/login') setState({ user: null });
    throw new ApiError(res.status, data?.detail ?? null);
  }
  return data;
}

// ---------- cached reference data ----------
export async function loadHierarchy() {
  if (state.hierarchy) return state.hierarchy;
  const data = await api('/api/hierarchy');
  setState({ hierarchy: data });
  return data;
}
export async function loadCrops() {
  if (state.crops) return state.crops;
  const data = await api('/api/crops');
  const byId = Object.fromEntries(data.crops.map((c) => [c.id, c]));
  const value = { ...data, byId };
  setState({ crops: value });
  return value;
}
export async function loadConfig() {
  try {
    const h = await api('/api/health', { timeout: 8000 });
    setState({ config: { nasa_imagery_enabled: Boolean(h.nasa_imagery_enabled) } });
  } catch { setState({ config: { nasa_imagery_enabled: false } }); }
}
export async function refreshUser() {
  try {
    const { user } = await api('/api/auth/me');
    setState({ user });
  } catch {
    setState({ user: null });
  }
  return state.user;
}

export function findDistrict(h, id) { return h.districts.find((d) => d.id === id); }
export function findUpazila(d, key) { return d?.upazilas.find((u) => u.key === key); }
export function findUnion(u, id) { return u?.unions.find((x) => x.id === id); }
