// Saved farms + advice history (signed-in users).
import { api, findDistrict, findUnion, findUpazila, loadCrops, loadHierarchy } from '../api.js';
import { getLang, num, pick, t, taka } from '../i18n.js';
import { mountLocationPicker } from '../location-picker.js';
import { saveDraft, state } from '../store.js';
import { $, $$, esc, icon, toast } from '../ui.js';
import { runAnalysis } from './advisor.js';

const GOAL_EMOJI = { water_saving: '💧', soil_health: '🪱', max_profit: '💰' };

export async function render(view, { navigate }) {
  if (!state.user) {
    view.innerHTML = `<div class="card auth-card center stack"><span style="font-size:3rem">🌾</span>
      <h1>${esc(t('farmsTitle'))}</h1><p>${esc(t('needLogin'))}</p><p class="muted">${esc(t('loginBenefit'))}</p>
      <a class="btn btn-primary btn-block" href="#/login?next=farms">${esc(t('login'))}</a>
      <a class="btn btn-outline btn-block" href="#/signup?next=farms">${esc(t('signup'))}</a></div>`;
    return;
  }
  const [h, crops] = await Promise.all([loadHierarchy(), loadCrops()]);
  const lname = (o) => (o ? (getLang() === 'en' ? o.name_en : o.name_bn) : '');

  function placeOf(f) {
    const d = findDistrict(h, f.district_id); const u = findUpazila(d, f.upazila_key); const un = findUnion(u, f.union_id);
    return [lname(un), lname(u), lname(d)].filter(Boolean).join(', ');
  }

  async function load() {
    view.innerHTML = `<div class="row between"><h1 style="margin:0">🌾 ${esc(t('farmsTitle'))}</h1>
        <button class="btn btn-primary" id="btn-add" type="button">${icon.plus}${esc(t('addFarm'))}</button></div>
      <div id="form-slot"></div>
      <div id="farm-list" class="grid grid-2" style="margin-top:16px"><div class="card">${esc(t('loading'))}</div></div>
      <div class="section-title"><span class="emoji">🕘</span><h2>${esc(t('history'))}</h2></div>
      <div id="history" class="stack"></div>`;
    $('#btn-add', view).addEventListener('click', () => openForm(null));
    let farms = []; let analyses = [];
    try {
      [{ farms }, { analyses }] = await Promise.all([api('/api/farms'), api('/api/analyses?limit=20')]);
    } catch (err) {
      $('#farm-list', view).innerHTML = `<div class="notice error">${esc(err.message)}</div>`;
      return;
    }
    $('#farm-list', view).innerHTML = farms.length ? farms.map((f) => {
      const c = crops.byId[f.past_crop];
      return `<article class="card farm-card stack">
        <div class="row between"><h3 style="margin:0">${esc(f.name)}</h3><span class="pill">${num(f.land_area_bigha)} ${esc(t('bigha'))}</span></div>
        <div class="meta">📍 ${esc(placeOf(f))}</div>
        <div class="meta">${esc(t('pastCrop'))}: ${esc(c ? `${c.icon} ${pick(c, 'short')}` : f.past_crop)} · ${num(f.monoculture_years)} ${esc(t('years'))} · ${GOAL_EMOJI[f.priority]} ${esc(t(`goal_${f.priority}`))}</div>
        <div class="row">
          <button class="btn btn-primary btn-sm" data-advise="${f.id}" type="button">${icon.sprout}${esc(t('getAdviceForFarm'))}</button>
          <button class="btn btn-outline btn-sm" data-edit="${f.id}" type="button">${esc(t('edit'))}</button>
          <button class="btn btn-ghost btn-sm" data-del="${f.id}" type="button" aria-label="${esc(t('delete'))}">${icon.trash}</button>
        </div></article>`;
    }).join('') : `<div class="card empty"><div class="emoji">🌱</div><p>${esc(t('noFarms'))}</p></div>`;

    $('#history', view).innerHTML = analyses.length ? analyses.map((a) => {
      const s = a.summary; const loc = s.location;
      const seq = s.sequence.map((x) => `${x.icon} ${getLang() === 'en' ? x.short_en : x.short_bn}`).join(' → ');
      const pc = s.impact.profit_change_bdt;
      return `<div class="card row">
        <div class="spacer"><strong>${esc(seq)}</strong><br>
          <span class="small muted">${esc(getLang() === 'en' ? (loc.union_name_en || loc.upazila_name_en || loc.district_name_en) : (loc.union_name_bn || loc.upazila_name_bn || loc.district_name_bn))} · ${esc(a.created_at.slice(0, 10))}
          · ${esc(t(pc >= 0 ? 'profitUp' : 'profitDown'))}: ${taka(Math.abs(pc))}</span></div>
        <button class="btn btn-outline btn-sm" data-rerun="${a.id}" type="button">${esc(t('getAdviceForFarm'))}</button>
        <button class="btn btn-ghost btn-sm" data-hdel="${a.id}" type="button" aria-label="${esc(t('delete'))}">${icon.trash}</button></div>`;
    }).join('') : `<p class="muted">${esc(t('noHistory'))}</p>`;

    $$('[data-advise]', view).forEach((b) => b.addEventListener('click', () => {
      const f = farms.find((x) => x.id === Number(b.dataset.advise));
      const draft = { region_id: f.district_id, upazila: f.upazila_key || '', union_id: f.union_id || '', past_crop: f.past_crop,
        monoculture_years: f.monoculture_years, land_area_bigha: f.land_area_bigha, priority: f.priority, farm_id: f.id };
      saveDraft(draft);
      runAnalysis(view, draft, navigate);
    }));
    $$('[data-edit]', view).forEach((b) => b.addEventListener('click', () => openForm(farms.find((x) => x.id === Number(b.dataset.edit)))));
    $$('[data-del]', view).forEach((b) => b.addEventListener('click', async () => {
      if (!window.confirm(t('confirmDelete'))) return;
      try { await api(`/api/farms/${b.dataset.del}`, { method: 'DELETE' }); toast(t('farmDeleted'), 'success'); load(); }
      catch (err) { toast(err.message, 'error'); }
    }));
    $$('[data-rerun]', view).forEach((b) => b.addEventListener('click', () => {
      const a = analyses.find((x) => x.id === Number(b.dataset.rerun));
      const draft = { ...a.request, upazila: a.request.upazila || '', union_id: a.request.union_id || '', farm_id: a.farm_id };
      saveDraft(draft);
      runAnalysis(view, draft, navigate);
    }));
    $$('[data-hdel]', view).forEach((b) => b.addEventListener('click', async () => {
      try { await api(`/api/analyses/${b.dataset.hdel}`, { method: 'DELETE' }); load(); } catch (err) { toast(err.message, 'error'); }
    }));
  }

  async function openForm(farm) {
    const f = farm || { name: '', district_id: state.user.district_id || '', upazila_key: '', union_id: '', land_area_bigha: 2,
      past_crop: 'boro_rice', monoculture_years: 1, priority: 'water_saving' };
    const loc = { region_id: f.district_id, upazila: f.upazila_key || '', union_id: f.union_id || '' };
    const slot = $('#form-slot', view);
    slot.innerHTML = `<form class="card" id="farm-form" style="margin-top:16px" novalidate>
      <h2>${esc(farm ? t('edit') : t('addFarm'))}</h2>
      <label class="field"><span>${esc(t('farmName'))}</span><input class="input" id="ff-name" maxlength="60" required value="${esc(f.name)}" placeholder="${esc(t('farmNameHint'))}"></label>
      <div id="ff-loc"></div>
      <div class="grid grid-3" style="margin-top:8px">
        <label class="field"><span>${esc(t('pastCrop'))}</span><select class="input" id="ff-crop">
          ${crops.past_crop_choices.map((id) => crops.byId[id]).map((c) => `<option value="${c.id}" ${c.id === f.past_crop ? 'selected' : ''}>${esc(c.icon)} ${esc(pick(c, 'short'))}</option>`).join('')}</select></label>
        <label class="field"><span>${esc(t('q2years'))}</span><input class="input" id="ff-years" type="number" inputmode="numeric" min="0" max="30" value="${esc(f.monoculture_years)}"></label>
        <label class="field"><span>${esc(t('q2land'))} (${esc(t('bigha'))})</span><input class="input" id="ff-land" type="number" inputmode="decimal" min="0.1" step="0.5" value="${esc(f.land_area_bigha)}"></label>
      </div>
      <label class="field"><span>${esc(t('goal'))}</span><select class="input" id="ff-goal">
        ${['water_saving', 'soil_health', 'max_profit'].map((g) => `<option value="${g}" ${g === f.priority ? 'selected' : ''}>${GOAL_EMOJI[g]} ${esc(t(`goal_${g}`))}</option>`).join('')}</select></label>
      <div class="row"><button class="btn btn-primary" type="submit">${icon.save}${esc(t('save'))}</button>
        <button class="btn btn-ghost" type="button" id="ff-cancel">${esc(t('cancel'))}</button></div>
    </form>`;
    await mountLocationPicker($('#ff-loc', slot), loc, (v) => Object.assign(loc, v), { showLocate: true });
    $('#ff-cancel', slot).addEventListener('click', () => { slot.innerHTML = ''; });
    $('#farm-form', slot).addEventListener('submit', async (e) => {
      e.preventDefault();
      if (!loc.region_id) { toast(t('needDistrict'), 'error'); return; }
      const body = { name: $('#ff-name', slot).value.trim() || t('farmsTitle'), district_id: loc.region_id,
        upazila_key: loc.upazila || null, union_id: loc.union_id || null,
        land_area_bigha: Number($('#ff-land', slot).value), past_crop: $('#ff-crop', slot).value,
        monoculture_years: Number($('#ff-years', slot).value), priority: $('#ff-goal', slot).value };
      try {
        await api(farm ? `/api/farms/${farm.id}` : '/api/farms', { method: farm ? 'PUT' : 'POST', body });
        toast(t('farmSaved'), 'success');
        load();
      } catch (err) { toast(err.message, 'error', 6000); }
    });
    slot.scrollIntoView({ behavior: 'smooth' });
  }

  await load();
}
