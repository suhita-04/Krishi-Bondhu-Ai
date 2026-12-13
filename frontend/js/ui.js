// DOM helpers, icons, toasts and small reusable widgets.
import { t, num } from './i18n.js';

const ESC = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
/** Escape any text that came from the API or the user before putting it in HTML. */
export const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ESC[c]);

export const $ = (sel, root = document) => root.querySelector(sel);
export const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

const P = (d) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
export const icon = {
  home: P('<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V21h14V9.5"/><path d="M10 21v-6h4v6"/>'),
  sprout: P('<path d="M12 21v-9"/><path d="M12 12C12 7 8 4 3 4c0 5 4 8 9 8Z"/><path d="M12 14c0-4 3-7 8-7 0 4-3 7-8 7Z"/>'),
  map: P('<path d="m9 4-6 2.5v13L9 17l6 2.5 6-2.5v-13L15 6.5 9 4Z"/><path d="M9 4v13M15 6.5v13"/>'),
  drop: P('<path d="M12 3s7 7.5 7 12a7 7 0 0 1-14 0c0-4.5 7-12 7-12Z"/>'),
  farm: P('<path d="M3 21h18"/><path d="M5 21V10l7-5 7 5v11"/><path d="M9 21v-6h6v6"/>'),
  user: P('<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 4-7 8-7s8 3 8 7"/>'),
  pin: P('<path d="M12 21s-7-6.2-7-12a7 7 0 0 1 14 0c0 5.8-7 12-7 12Z"/><circle cx="12" cy="9" r="2.5"/>'),
  speaker: P('<path d="M4 9v6h4l5 4V5L8 9H4Z"/><path d="M16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12"/>'),
  stop: P('<rect x="6" y="6" width="12" height="12" rx="2"/>'),
  print: P('<path d="M6 9V3h12v6"/><rect x="4" y="9" width="16" height="8" rx="2"/><path d="M7 14h10v7H7z"/>'),
  save: P('<path d="M5 3h11l3 3v15H5z"/><path d="M8 3v6h8V3M8 21v-7h8v7"/>'),
  arrowR: P('<path d="M5 12h14M13 6l6 6-6 6"/>'),
  arrowL: P('<path d="M19 12H5M11 6l-6 6 6 6"/>'),
  phone: P('<path d="M5 3h4l2 5-2.5 1.5a11 11 0 0 0 6 6L16 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 5a2 2 0 0 1 2-2Z"/>'),
  satellite: P('<path d="m13 7 4 4"/><path d="M7.5 11.5 12.5 6.5l5 5-5 5z"/><path d="M4 20a6 6 0 0 1 6-6"/><path d="M4 16a2 2 0 0 1 2-2"/>'),
  plus: P('<path d="M12 5v14M5 12h14"/>'),
  trash: P('<path d="M4 7h16M9 7V4h6v3M6 7l1 14h10l1-14"/>'),
  logout: P('<path d="M15 4h4v16h-4"/><path d="M10 16l-4-4 4-4M6 12h10"/>'),
};

export function toast(message, kind = 'info', ms = 3800) {
  const root = document.getElementById('toast-root');
  if (!root) return;
  const el = document.createElement('div');
  el.className = `toast ${kind}`;
  el.textContent = message;
  root.appendChild(el);
  setTimeout(() => el.remove(), ms);
}

export function loadingBlock() {
  return `<div class="loading-screen"><div class="spinner" aria-hidden="true"></div><p>${esc(t('loading'))}</p></div>`;
}

export function errorBlock(message, retryId = 'btn-retry') {
  return `<div class="card center stack"><div class="notice error">${esc(message)}</div>
    <button class="btn btn-outline" id="${retryId}" type="button">${esc(t('retry'))}</button></div>`;
}

/** Number stepper widget. Returns HTML; call bindStepper(root) after inserting. */
export function stepper(id, value, { min = 0, max = 100, step = 1, label = '' } = {}) {
  return `<div class="stepper" data-stepper="${id}" data-min="${min}" data-max="${max}" data-step="${step}" role="group" aria-label="${esc(label)}">
    <button type="button" data-dir="-1" aria-label="−">−</button>
    <output id="${id}" data-value="${value}">${num(value)}</output>
    <button type="button" data-dir="1" aria-label="+">+</button></div>`;
}
export function bindStepper(root, onChange) {
  $$('[data-stepper]', root).forEach((box) => {
    const out = box.querySelector('output');
    const min = Number(box.dataset.min); const max = Number(box.dataset.max); const step = Number(box.dataset.step);
    box.querySelectorAll('button').forEach((b) => b.addEventListener('click', () => {
      let v = Number(out.dataset.value) + Number(b.dataset.dir) * step;
      v = Math.min(max, Math.max(min, Math.round(v * 100) / 100));
      out.dataset.value = v;
      out.textContent = num(v);
      onChange?.(box.dataset.stepper, v);
    }));
  });
}

export function setPressed(group, value, attr = 'value') {
  $$('[aria-pressed]', group).forEach((b) => b.setAttribute('aria-pressed', String(b.dataset[attr] === String(value))));
}

export function levelClass(level) { return level === 'high' ? 'high' : level === 'moderate' ? 'moderate' : 'low'; }

export function confirmDialog(message) {
  return window.confirm(message);
}
