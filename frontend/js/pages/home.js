import { t, getLang, num } from '../i18n.js';
import { state } from '../store.js';
import { esc, icon } from '../ui.js';

export async function render(view) {
  const user = state.user;
  const last = state.lastResult;
  view.innerHTML = `
    <section class="hero">
      <img class="hero-art" src="assets/icons/logo.svg" alt="">
      ${user ? `<p class="pill mustard" style="color:#5b4000">${esc(t('welcomeBack'))}, ${esc(user.name)} 👋</p>` : ''}
      <h1>${esc(t('heroTitle'))}</h1>
      <p>${esc(t('heroText'))}</p>
      <div class="row">
        <a class="btn btn-accent btn-lg" href="#/advisor">${icon.sprout}${esc(t('heroCta'))}</a>
        <a class="btn btn-outline" href="#/map" style="background:transparent;color:#fff;border-color:rgba(255,255,255,.6)">${icon.map}${esc(t('heroSecondary'))}</a>
      </div>
    </section>

    ${last ? `
    <a class="card row" href="#/result" style="margin-top:16px;text-decoration:none;color:inherit">
      <span style="font-size:2rem">${esc(last.plan.main_crop.icon)}</span>
      <span class="spacer"><strong>${esc(t('resTitle'))}</strong><br>
      <span class="muted small">${esc(last.plan[`headline_${getLang()}`])}</span></span>
      ${icon.arrowR}
    </a>` : ''}

    <div class="grid grid-2" style="margin-top:18px">
      ${[['🌾', 'feat1T', 'feat1D'], ['💰', 'feat2T', 'feat2D'], ['⚠️', 'feat3T', 'feat3D'], ['🔊', 'feat4T', 'feat4D']].map(([e, ti, d]) => `
        <div class="card feature"><span class="emoji" aria-hidden="true">${e}</span>
          <div><h3>${esc(t(ti))}</h3><p class="muted" style="margin:0">${esc(t(d))}</p></div></div>`).join('')}
    </div>

    <div class="section-title"><span class="emoji">🧭</span><h2>${esc(t('howTitle'))}</h2></div>
    <div class="card stack">
      ${['how1', 'how2', 'how3'].map((k, i) => `<div class="how-step"><span class="n">${i + 1}</span><span>${esc(t(k))}</span></div>`).join('')}
      <a class="btn btn-primary btn-block" href="#/advisor">${esc(t('heroCta'))} ${icon.arrowR}</a>
    </div>

    ${user ? `
      <a class="card row" href="#/farms" style="margin-top:16px;text-decoration:none;color:inherit">${icon.farm}<strong class="spacer">${esc(t('myFarmsShort'))}</strong>${icon.arrowR}</a>`
    : `<div class="card stack" style="margin-top:16px">
        <div class="row"><span style="font-size:1.8rem">🔐</span><span class="spacer">${esc(t('loginBenefit'))}</span></div>
        <div class="row"><a class="btn btn-outline btn-sm" href="#/signup">${esc(t('signup'))}</a>
        <a class="btn btn-ghost btn-sm" href="#/login">${esc(t('login'))}</a></div></div>`}

    <div class="card helpline" style="margin-top:16px">
      <span style="font-size:2.2rem">☎️</span>
      <div class="spacer"><strong>${esc(t('helpTitle'))}</strong><br><span class="muted small">${esc(t('helpText'))}</span></div>
      <a class="big" href="tel:16123">${num(16123, { useGrouping: false })}</a>
    </div>
    <p class="center muted small" style="margin-top:14px">${esc(t('coverage'))}</p>
  `;
}
