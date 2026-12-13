// 3-step advice wizard: location → last crop → goal → run analysis.
import { api, loadCrops } from '../api.js';
import { getLang, t } from '../i18n.js';
import { mountLocationPicker } from '../location-picker.js';
import { getDraft, saveDraft, setState, state } from '../store.js';
import { $, $$, bindStepper, esc, icon, stepper, toast } from '../ui.js';

const GOALS = [
  { id: 'water_saving', emoji: '💧' },
  { id: 'soil_health', emoji: '🪱' },
  { id: 'max_profit', emoji: '💰' },
];

let running = null; // AbortController of an in-flight analysis

export async function runAnalysis(view, draft, navigate) {
  running?.abort();
  running = new AbortController();
  const steps = ['load1', 'load2', 'load3', 'load4'];
  view.innerHTML = `<div class="card loading-screen">
      <div class="spinner" aria-hidden="true"></div>
      <h2>${esc(t('getAdvice'))}…</h2>
      <ul class="loading-steps">${steps.map((s) => `<li data-s="${s}">${esc(t(s))}</li>`).join('')}</ul></div>`;
  const items = $$('.loading-steps li', view);
  let i = 0;
  const tick = setInterval(() => { if (i < items.length) items[i++].classList.add('on'); }, 450);
  try {
    const body = {
      region_id: draft.region_id, upazila: draft.upazila || null, union_id: draft.union_id || null,
      past_crop: draft.past_crop, monoculture_years: Number(draft.monoculture_years),
      land_area_bigha: Number(draft.land_area_bigha), priority: draft.priority,
      farm_id: draft.farm_id || null, save: Boolean(state.user),
    };
    const [result] = await Promise.all([
      api('/api/analyze', { method: 'POST', body, signal: running.signal, timeout: 45000 }),
      new Promise((r) => setTimeout(r, 1500)), // let the farmer see what is happening
    ]);
    clearInterval(tick);
    setState({ lastResult: result });
    navigate('result');
  } catch (err) {
    clearInterval(tick);
    if (running.signal.aborted) return;
    view.innerHTML = `<div class="card stack center"><div class="notice error">${esc(err.message)}</div>
      <div class="row" style="justify-content:center">
        <button class="btn btn-primary" id="btn-retry">${esc(t('retry'))}</button>
        <a class="btn btn-outline" href="#/advisor?step=1">${esc(t('back'))}</a></div></div>`;
    $('#btn-retry', view).addEventListener('click', () => runAnalysis(view, draft, navigate));
  }
}

export async function render(view, { params, navigate }) {
  const draft = getDraft();
  if (params.get('district')) {
    Object.assign(draft, { region_id: params.get('district'), upazila: params.get('upazila') || '',
      union_id: params.get('union') || '', farm_id: null });
    saveDraft(draft);
  }
  let step = Math.min(3, Math.max(1, Number(params.get('step')) || 1));
  if (step > 1 && !draft.region_id) step = 1;
  const crops = await loadCrops();
  const name = (c) => (getLang() === 'en' ? c.short_en : c.short_bn);

  const progress = () => `<ol class="wizard-steps">${['step1', 'step2', 'step3'].map((k, i) =>
    `<li data-n="${getLang() === 'bn' ? '১২৩'[i] : i + 1}" class="${i + 1 < step ? 'done' : i + 1 === step ? 'current' : ''}">${esc(t(k))}</li>`).join('')}</ol>`;

  function go(n) { navigate(`advisor?step=${n}`); }

  if (step === 1) {
    view.innerHTML = `<h1>${esc(t('advTitle'))}</h1>${progress()}
      <div class="card"><h2>${esc(t('q1'))}</h2><div id="loc"></div>
      <div class="wizard-nav"><button class="btn btn-primary btn-lg" id="next" type="button">${esc(t('next'))} ${icon.arrowR}</button></div></div>`;
    await mountLocationPicker($('#loc', view), draft, (v) => { Object.assign(draft, v); saveDraft(draft); });
    $('#next', view).addEventListener('click', () => {
      if (!draft.region_id) { toast(t('needDistrict'), 'error'); return; }
      go(2);
    });
    return;
  }

  if (step === 2) {
    const choices = crops.past_crop_choices.map((id) => crops.byId[id]).filter(Boolean);
    view.innerHTML = `<h1>${esc(t('advTitle'))}</h1>${progress()}
      <div class="card">
        <h2>${esc(t('q2'))}</h2>
        <div class="choices" id="crop-grid">
          ${choices.map((c) => `<button type="button" class="choice" aria-pressed="${c.id === draft.past_crop}" data-value="${esc(c.id)}">
            <span class="emoji" aria-hidden="true">${esc(c.icon)}</span><span class="title">${esc(name(c))}</span></button>`).join('')}
        </div>
        <div class="grid grid-2" style="margin-top:22px">
          <div><span class="field-label">${esc(t('q2years'))}</span>
            ${stepper('years', draft.monoculture_years, { min: 0, max: 30, step: 1, label: t('q2years') })}
            <span class="hint small muted">${esc(t('years'))}</span></div>
          <div><span class="field-label">${esc(t('q2land'))}</span>
            ${stepper('land', draft.land_area_bigha, { min: 0.5, max: 500, step: 0.5, label: t('q2land') })}
            <span class="hint small muted">${esc(t('bigha'))} · ${esc(t('landHint'))}</span></div>
        </div>
        <div class="wizard-nav">
          <button class="btn btn-outline" id="back" type="button">${icon.arrowL} ${esc(t('back'))}</button>
          <button class="btn btn-primary" id="next" type="button">${esc(t('next'))} ${icon.arrowR}</button></div>
      </div>`;
    $$('#crop-grid .choice', view).forEach((b) => b.addEventListener('click', () => {
      draft.past_crop = b.dataset.value; saveDraft(draft);
      $$('#crop-grid .choice', view).forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
    }));
    bindStepper(view, (id, v) => {
      if (id === 'years') draft.monoculture_years = v;
      if (id === 'land') draft.land_area_bigha = v;
      saveDraft(draft);
    });
    $('#back', view).addEventListener('click', () => go(1));
    $('#next', view).addEventListener('click', () => go(3));
    return;
  }

  view.innerHTML = `<h1>${esc(t('advTitle'))}</h1>${progress()}
    <div class="card">
      <h2>${esc(t('q3'))}</h2>
      <div class="choices wide" id="goal-grid">
        ${GOALS.map((g) => `<button type="button" class="choice" aria-pressed="${g.id === draft.priority}" data-value="${g.id}">
          <span class="emoji" aria-hidden="true">${g.emoji}</span>
          <span><span class="title">${esc(t(`goal_${g.id}`))}</span><br><span class="desc">${esc(t(`goal_${g.id}_d`))}</span></span></button>`).join('')}
      </div>
      <div class="wizard-nav">
        <button class="btn btn-outline" id="back" type="button">${icon.arrowL} ${esc(t('back'))}</button>
        <button class="btn btn-accent btn-lg" id="go" type="button">${icon.sprout} ${esc(t('getAdvice'))}</button></div>
    </div>`;
  $$('#goal-grid .choice', view).forEach((b) => b.addEventListener('click', () => {
    draft.priority = b.dataset.value; saveDraft(draft);
    $$('#goal-grid .choice', view).forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
  }));
  $('#back', view).addEventListener('click', () => go(2));
  $('#go', view).addEventListener('click', () => runAnalysis(view, draft, navigate));
  return () => running?.abort();
}
