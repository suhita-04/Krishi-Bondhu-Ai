// Tiny app state + safe browser storage (storage can be unavailable in private mode / webviews).

function safe(area) {
  return {
    get(key, fallback = null) {
      try {
        const raw = area.getItem(key);
        if (raw === null) return fallback;
        try { return JSON.parse(raw); } catch { return raw; }
      } catch { return fallback; }
    },
    set(key, value) {
      try { area.setItem(key, typeof value === 'string' ? value : JSON.stringify(value)); } catch { /* ignore */ }
    },
    remove(key) { try { area.removeItem(key); } catch { /* ignore */ } },
  };
}

const memory = new Map();
const memoryArea = {
  getItem: (k) => (memory.has(k) ? memory.get(k) : null),
  setItem: (k, v) => memory.set(k, String(v)),
  removeItem: (k) => memory.delete(k),
};

function area(name) {
  try { const a = window[name]; a.setItem('__t', '1'); a.removeItem('__t'); return a; } catch { return memoryArea; }
}

export const storage = safe(area('localStorage'));
export const session = safe(area('sessionStorage'));

const listeners = new Set();
export const state = {
  user: null,          // signed-in user or null
  hierarchy: null,     // cached location tree
  crops: null,         // cached crop catalogue
  config: null,        // server feature flags
  lastResult: session.get('kb_last_result'),
};

export function setState(patch) {
  Object.assign(state, patch);
  if ('lastResult' in patch) session.set('kb_last_result', patch.lastResult);
  listeners.forEach((fn) => fn(state));
}
export function subscribe(fn) { listeners.add(fn); return () => listeners.delete(fn); }

// Wizard draft survives a page refresh.
const DRAFT_KEY = 'kb_advisor_draft';
export const defaultDraft = () => ({
  region_id: '', upazila: '', union_id: '', past_crop: 'boro_rice', monoculture_years: 3,
  land_area_bigha: 2, priority: 'water_saving', farm_id: null,
});
export function getDraft() { return { ...defaultDraft(), ...(storage.get(DRAFT_KEY) || {}) }; }
export function saveDraft(d) { storage.set(DRAFT_KEY, d); }
