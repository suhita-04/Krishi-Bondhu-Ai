// App shell: router, header/tab navigation, language & text size, session.
import { api, loadConfig, refreshUser } from './api.js';
import { applyStaticTranslations, getLang, setLang, t } from './i18n.js';
import { state, storage, subscribe } from './store.js';
import { esc, icon } from './ui.js';
import { stopSpeaking } from './voice.js';

import * as home from './pages/home.js';
import * as advisor from './pages/advisor.js';
import * as result from './pages/result.js';
import * as mapPage from './pages/map.js';
import * as calculator from './pages/calculator.js';
import * as auth from './pages/auth.js';
import * as farms from './pages/farms.js';
import * as about from './pages/about.js';

const ROUTES = {
  '': home, advisor, result, map: mapPage, calculator,
  login: auth.login, signup: auth.signup, account: auth.account,
  farms, about,
};

const NAV = [
  { route: '', key: 'nav_home', icon: 'home' },
  { route: 'advisor', key: 'nav_advisor', icon: 'sprout' },
  { route: 'map', key: 'nav_map', icon: 'map' },
  { route: 'calculator', key: 'nav_calc', icon: 'drop' },
  { route: 'farms', key: 'nav_farms', icon: 'farm' },
];

let cleanup = null;     // page teardown function

export function navigate(path) {
  if (location.hash === `#/${path}`) render();
  else location.hash = `#/${path}`;
}

function parseHash() {
  const raw = location.hash.replace(/^#\/?/, '');
  const [route, query = ''] = raw.split('?');
  return { route: route.split('/')[0], params: new URLSearchParams(query) };
}

function renderChrome(route) {
  const top = document.getElementById('top-nav');
  const tab = document.getElementById('tabbar');
  const items = [...NAV, { route: 'about', key: 'nav_about', icon: 'satellite' }];
  top.innerHTML = items.map((n) =>
    `<a href="#/${n.route}" class="${n.route === route ? 'active' : ''}" ${n.route === route ? 'aria-current="page"' : ''}>${esc(t(n.key))}</a>`).join('');
  tab.innerHTML = NAV.map((n) =>
    `<a href="#/${n.route}" class="${n.route === route ? 'active' : ''}" ${n.route === route ? 'aria-current="page"' : ''}>${icon[n.icon]}<span>${esc(t(n.key))}</span></a>`).join('');

  document.getElementById('btn-lang').textContent = getLang() === 'bn' ? 'EN' : 'বাংলা';
  const userBtn = document.getElementById('btn-user');
  if (state.user) {
    userBtn.href = '#/account';
    userBtn.innerHTML = `${icon.user}<span class="label">${esc(state.user.name.split(' ')[0])}</span>`;
    userBtn.setAttribute('aria-label', t('account'));
  } else {
    userBtn.href = '#/login';
    userBtn.innerHTML = `${icon.user}<span class="label">${esc(t('login'))}</span>`;
    userBtn.setAttribute('aria-label', t('login'));
  }
  applyStaticTranslations();
  document.title = `${t('brand')} — ${t('tagline')}`;
}

async function render() {
  const { route, params } = parseHash();
  const page = ROUTES[route] || home;
  stopSpeaking();
  if (typeof cleanup === 'function') { try { cleanup(); } catch { /* ignore */ } }
  cleanup = null;
  renderChrome(route in ROUTES ? route : '');
  const view = document.getElementById('view');
  try {
    cleanup = await page.render(view, { params, navigate });
  } catch (err) {
    console.error(err);
    view.innerHTML = `<div class="card"><div class="notice error">${esc(err.message || t('networkError'))}</div></div>`;
  }
  if (!params.get('keepScroll')) window.scrollTo({ top: 0 });
  document.getElementById('main').focus({ preventScroll: true });
}

function initControls() {
  document.getElementById('btn-lang').addEventListener('click', () => {
    setLang(getLang() === 'bn' ? 'en' : 'bn');
    if (state.user) api('/api/auth/me', { method: 'PATCH', body: { language: getLang() } }).catch(() => {});
    render();
  });
  const sizeBtn = document.getElementById('btn-text-size');
  const applySize = () => document.documentElement.classList.toggle('text-large', storage.get('kb_text_large') === true);
  sizeBtn.addEventListener('click', () => {
    storage.set('kb_text_large', !(storage.get('kb_text_large') === true));
    applySize();
  });
  applySize();
}

async function boot() {
  document.documentElement.lang = getLang();
  initControls();
  let lastUserId = undefined;
  subscribe((s) => {
    const id = s.user?.id ?? null;
    if (id !== lastUserId) { lastUserId = id; renderChrome(parseHash().route); }
  });
  await Promise.all([refreshUser(), loadConfig()]);
  if (state.user?.language && !storage.get('kb_lang')) setLang(state.user.language);
  window.addEventListener('hashchange', render);
  render();
}

boot();
