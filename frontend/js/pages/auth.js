// Sign in, sign up and account pages (phone number + password; session in an httpOnly cookie).
import { api, loadHierarchy } from '../api.js';
import { getLang, t } from '../i18n.js';
import { setState, state } from '../store.js';
import { $, esc, icon, toast } from '../ui.js';

const BN_DIGITS = '০১২৩৪৫৬৭৮৯';
const toLatinDigits = (s) => s.replace(/[০-৯]/g, (d) => String(BN_DIGITS.indexOf(d)));

function passwordField(id, label, hint, autocomplete) {
  return `<label class="field"><span>${esc(label)}</span>
    <div class="password-wrap">
      <input class="input" id="${id}" type="password" autocomplete="${autocomplete}" minlength="6" maxlength="128" required>
      <button type="button" class="btn btn-ghost btn-sm" data-toggle="${id}">${esc(t('show'))}</button>
    </div>${hint ? `<span class="hint">${esc(hint)}</span>` : ''}</label>`;
}
function bindPasswordToggles(root) {
  root.querySelectorAll('[data-toggle]').forEach((b) => b.addEventListener('click', () => {
    const inp = $(`#${b.dataset.toggle}`, root);
    const show = inp.type === 'password';
    inp.type = show ? 'text' : 'password';
    b.textContent = t(show ? 'hide' : 'show');
  }));
}
function showFieldErrors(form, err) {
  form.querySelectorAll('.field-error').forEach((e) => e.remove());
  form.querySelectorAll('[aria-invalid]').forEach((e) => e.removeAttribute('aria-invalid'));
  const box = $('.form-error', form);
  box.textContent = err.message;
  box.classList.remove('hidden');
  const map = { invalid_phone: 'f-phone', phone_taken: 'f-phone', password_too_short: 'f-pass', password_too_common: 'f-pass',
    password_too_long: 'f-pass', invalid_credentials: 'f-pass', wrong_password: 'f-cur' };
  const target = map[err.code] && $(`#${map[err.code]}`, form);
  if (target) { target.setAttribute('aria-invalid', 'true'); target.focus(); }
}
function afterAuth(params, navigate) {
  const next = params.get('next');
  navigate(next && /^[a-z]+$/.test(next) ? next : 'farms');
}

export const login = {
  async render(view, { params, navigate }) {
    if (state.user) { afterAuth(params, navigate); return; }
    view.innerHTML = `<div class="card auth-card">
      <div class="center"><span style="font-size:2.6rem">🔐</span><h1>${esc(t('loginTitle'))}</h1></div>
      <form id="form" novalidate>
        <div class="notice error hidden form-error" role="alert"></div>
        <label class="field"><span>${esc(t('phone'))}</span>
          <input class="input" id="f-phone" type="tel" inputmode="numeric" autocomplete="tel" placeholder="01XXXXXXXXX" required maxlength="20">
          <span class="hint">${esc(t('phoneHint'))}</span></label>
        ${passwordField('f-pass', t('password'), '', 'current-password')}
        <button class="btn btn-primary btn-block btn-lg" type="submit">${esc(t('login'))}</button>
      </form>
      <p class="center" style="margin-top:16px">${esc(t('noAccount'))} <a href="#/signup${params.get('next') ? `?next=${esc(params.get('next'))}` : ''}"><strong>${esc(t('signup'))}</strong></a></p>
      <p class="center small muted">${esc(t('helpText'))}: <a href="tel:16123">16123</a></p>
    </div>`;
    const form = $('#form', view);
    bindPasswordToggles(form);
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const btn = form.querySelector('[type=submit]');
      btn.disabled = true;
      try {
        const { user } = await api('/api/auth/login', { method: 'POST', body: {
          phone: toLatinDigits($('#f-phone', form).value.trim()), password: $('#f-pass', form).value } });
        setState({ user });
        toast(t('loginOk'), 'success');
        afterAuth(params, navigate);
      } catch (err) { showFieldErrors(form, err); btn.disabled = false; }
    });
  },
};

export const signup = {
  async render(view, { params, navigate }) {
    if (state.user) { afterAuth(params, navigate); return; }
    const h = await loadHierarchy();
    view.innerHTML = `<div class="card auth-card">
      <div class="center"><span style="font-size:2.6rem">👩‍🌾</span><h1>${esc(t('signupTitle'))}</h1></div>
      <form id="form" novalidate>
        <div class="notice error hidden form-error" role="alert"></div>
        <label class="field"><span>${esc(t('name'))}</span>
          <input class="input" id="f-name" autocomplete="name" required minlength="2" maxlength="60"></label>
        <label class="field"><span>${esc(t('phone'))}</span>
          <input class="input" id="f-phone" type="tel" inputmode="numeric" autocomplete="tel" placeholder="01XXXXXXXXX" required maxlength="20">
          <span class="hint">${esc(t('phoneHint'))}</span></label>
        ${passwordField('f-pass', t('password'), t('passwordHint'), 'new-password')}
        <label class="field"><span>${esc(t('myDistrict'))}</span>
          <select class="input" id="f-district"><option value="">—</option>
          ${h.districts.map((d) => `<option value="${esc(d.id)}">${esc(getLang() === 'en' ? d.name_en : d.name_bn)}</option>`).join('')}</select></label>
        <p class="small muted">🔒 ${esc(t('privacyNote'))}</p>
        <button class="btn btn-primary btn-block btn-lg" type="submit">${esc(t('signup'))}</button>
      </form>
      <p class="center" style="margin-top:16px">${esc(t('haveAccount'))} <a href="#/login"><strong>${esc(t('login'))}</strong></a></p>
    </div>`;
    const form = $('#form', view);
    bindPasswordToggles(form);
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const name = $('#f-name', form).value.trim();
      if (name.length < 2) { showFieldErrors(form, { message: t('name'), code: '' }); $('#f-name', form).focus(); return; }
      const btn = form.querySelector('[type=submit]');
      btn.disabled = true;
      try {
        const { user } = await api('/api/auth/signup', { method: 'POST', body: {
          name, phone: toLatinDigits($('#f-phone', form).value.trim()), password: $('#f-pass', form).value,
          district_id: $('#f-district', form).value || null } });
        setState({ user });
        toast(t('signupOk'), 'success');
        afterAuth(params, navigate);
      } catch (err) { showFieldErrors(form, err); btn.disabled = false; }
    });
  },
};

export const account = {
  async render(view, { navigate }) {
    if (!state.user) { navigate('login?next=account'); return; }
    const h = await loadHierarchy();
    const u = state.user;
    view.innerHTML = `<h1>👤 ${esc(t('account'))}</h1>
      <div class="grid grid-2">
        <form class="card" id="profile">
          <h2>${esc(u.name)}</h2>
          <p class="muted">${esc(u.phone_masked)} · ${esc(t('memberSince'))} ${esc((u.created_at || '').slice(0, 10))}</p>
          <label class="field"><span>${esc(t('name'))}</span><input class="input" id="p-name" value="${esc(u.name)}" maxlength="60" required></label>
          <label class="field"><span>${esc(t('myDistrict'))}</span><select class="input" id="p-district"><option value="">—</option>
            ${h.districts.map((d) => `<option value="${esc(d.id)}" ${d.id === u.district_id ? 'selected' : ''}>${esc(getLang() === 'en' ? d.name_en : d.name_bn)}</option>`).join('')}</select></label>
          <button class="btn btn-primary" type="submit">${icon.save}${esc(t('save'))}</button>
        </form>
        <form class="card" id="pw" novalidate>
          <h2>${esc(t('changePassword'))}</h2>
          <div class="notice error hidden form-error" role="alert"></div>
          ${passwordField('f-cur', t('currentPassword'), '', 'current-password')}
          ${passwordField('f-pass', t('newPassword'), t('passwordHint'), 'new-password')}
          <button class="btn btn-outline" type="submit">${esc(t('changePassword'))}</button>
        </form>
      </div>
      <div class="row" style="margin-top:16px">
        <a class="btn btn-outline" href="#/farms">${icon.farm}${esc(t('farmsTitle'))}</a>
        <button class="btn btn-primary" id="btn-logout" type="button">${icon.logout}${esc(t('logout'))}</button>
        <span class="spacer"></span>
        <button class="btn btn-danger btn-sm" id="btn-delete" type="button">${icon.trash}${esc(t('deleteAccount'))}</button>
      </div>`;

    $('#profile', view).addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        const { user } = await api('/api/auth/me', { method: 'PATCH', body: { name: $('#p-name', view).value.trim(), district_id: $('#p-district', view).value || null } });
        setState({ user });
        toast(t('profileSaved'), 'success');
      } catch (err) { toast(err.message, 'error'); }
    });
    const pw = $('#pw', view);
    bindPasswordToggles(pw);
    pw.addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await api('/api/auth/change-password', { method: 'POST', body: { current_password: $('#f-cur', pw).value, new_password: $('#f-pass', pw).value } });
        toast(t('passwordChanged'), 'success');
        pw.reset();
        $('.form-error', pw).classList.add('hidden');
      } catch (err) { showFieldErrors(pw, err); }
    });
    $('#btn-logout', view).addEventListener('click', async () => {
      try { await api('/api/auth/logout', { method: 'POST' }); } catch { /* ignore */ }
      setState({ user: null });
      toast(t('loggedOut'), 'success');
      navigate('');
    });
    $('#btn-delete', view).addEventListener('click', async () => {
      if (!window.confirm(t('deleteAccountConfirm'))) return;
      try {
        await api('/api/auth/me', { method: 'DELETE' });
        setState({ user: null });
        toast(t('accountDeleted'), 'success');
        navigate('');
      } catch (err) { toast(err.message, 'error'); }
    });
  },
};
