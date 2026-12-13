// Irrigation water & pumping-cost calculator + land unit converter (runs fully in the browser).
import { loadCrops } from '../api.js';
import { num, pick, t, taka } from '../i18n.js';
import { storage } from '../store.js';
import { $, $$, esc } from '../ui.js';

const SQM_PER_BIGHA = 1337.8; // 33 decimal × 40.47 m²
const EFFECTIVE_RAIN_SHARE = { rabi: 0.1, kharif1: 0.35, kharif2: 0.75 }; // share of need met by rain
const APPLICATION_EFFICIENCY = 0.7; // field losses (seepage, evaporation)

export async function render(view) {
  const crops = await loadCrops();
  const saved = storage.get('kb_calc') || {};
  const s = { crop: 'mustard', land: 2, pump: 'diesel', hp: 5, diesel: 108, power: 5.25, ...saved };
  const list = crops.crops.filter((c) => c.id !== 'aman_rice_submergence');

  view.innerHTML = `
    <h1>💧 ${esc(t('calcTitle'))}</h1>
    <p class="muted">${esc(t('calcIntro'))}</p>
    <div class="grid grid-2">
      <div class="card">
        <label class="field"><span>${esc(t('crop'))}</span>
          <select class="input" id="c-crop">${list.map((c) => `<option value="${esc(c.id)}" ${c.id === s.crop ? 'selected' : ''}>${esc(c.icon)} ${esc(pick(c, 'short'))}</option>`).join('')}</select></label>
        <label class="field"><span>${esc(t('q2land'))} (${esc(t('bigha'))})</span>
          <input class="input" id="c-land" type="number" inputmode="decimal" min="0.1" step="0.5" value="${esc(s.land)}"></label>
        <span class="field-label">${esc(t('pumpType'))}</span>
        <div class="choices" style="grid-template-columns:1fr 1fr;margin-bottom:16px">
          <button type="button" class="choice" data-pump="diesel" aria-pressed="${s.pump === 'diesel'}"><span class="emoji">⛽</span><span class="title">${esc(t('diesel'))}</span></button>
          <button type="button" class="choice" data-pump="electric" aria-pressed="${s.pump === 'electric'}"><span class="emoji">⚡</span><span class="title">${esc(t('electric'))}</span></button>
        </div>
        <label class="field"><span>${esc(t('pumpHp'))}</span>
          <input class="input" id="c-hp" type="number" inputmode="decimal" min="1" max="50" step="0.5" value="${esc(s.hp)}"></label>
        <label class="field" id="f-diesel"><span>${esc(t('fuelPrice'))}</span>
          <input class="input" id="c-diesel" type="number" inputmode="decimal" min="1" step="1" value="${esc(s.diesel)}"></label>
        <label class="field" id="f-power"><span>${esc(t('powerPrice'))}</span>
          <input class="input" id="c-power" type="number" inputmode="decimal" min="0.5" step="0.25" value="${esc(s.power)}"></label>
      </div>
      <div class="stack" id="c-out"></div>
    </div>

    <div class="section-title"><span class="emoji">📐</span><h2>${esc(t('converter'))}</h2></div>
    <div class="card">
      <div class="grid grid-4" id="conv">
        ${[['bigha', 1], ['decimal', 33], ['acre', 0.33], ['hectare', 0.1338]].map(([u, f]) => `
          <label class="field"><span>${esc(t(u))}</span><input class="input" type="number" inputmode="decimal" step="any" data-unit="${u}" data-f="${f}" value="${f}"></label>`).join('')}
      </div>
      <p class="small muted" style="margin:0">${esc(t('landHint'))}</p>
    </div>`;

  function calc() {
    const c = crops.byId[s.crop];
    const land = Math.max(0, Number(s.land) || 0);
    const hp = Math.max(1, Number(s.hp) || 1);
    const irrigationMm = c.water_req_mm * (1 - (EFFECTIVE_RAIN_SHARE[c.season] ?? 0.1)) / APPLICATION_EFFICIENCY;
    const liters = irrigationMm / 1000 * SQM_PER_BIGHA * land * 1000; // mm → m³ → L
    const flowLph = hp * 7000; // typical centrifugal pump at shallow lift (~7 m³/h per HP)
    const hours = liters / flowLph;
    let usage; let cost;
    if (s.pump === 'diesel') { usage = hours * hp * 0.25; cost = usage * Number(s.diesel); }
    else { usage = hours * hp * 0.746 / 0.8; cost = usage * Number(s.power); }

    const boro = crops.byId.boro_rice;
    const boroMm = boro.water_req_mm * 0.9 / APPLICATION_EFFICIENCY;
    const boroHours = boroMm / 1000 * SQM_PER_BIGHA * land * 1000 / flowLph;
    const boroCost = s.pump === 'diesel' ? boroHours * hp * 0.25 * Number(s.diesel) : boroHours * hp * 0.746 / 0.8 * Number(s.power);

    $('#c-out', view).innerHTML = `
      <div class="card impact"><div class="emoji">💧</div><div class="value">${num(Math.round(liters / 1000))} m³</div>
        <div class="label">${esc(t('waterNeeded'))} (${num(Math.round(liters))} ${esc(t('liter'))})</div></div>
      <div class="grid grid-2">
        <div class="card impact"><div class="emoji">⏱️</div><div class="value">${num(Math.round(hours))}</div><div class="label">${esc(t('pumpHours'))} (${esc(t('hours'))})</div></div>
        <div class="card impact"><div class="emoji">${s.pump === 'diesel' ? '⛽' : '⚡'}</div><div class="value">${num(Math.round(usage))}</div><div class="label">${esc(t('fuelNeeded'))} (${esc(t(s.pump === 'diesel' ? 'liter' : 'unit'))})</div></div>
      </div>
      <div class="card impact" style="border:2px solid var(--green-600)"><div class="emoji">💰</div><div class="value">${taka(cost)}</div><div class="label">${esc(t('totalCost'))}</div></div>
      ${s.crop !== 'boro_rice' && boroCost > cost ? `<div class="notice">${esc(t('vsBoro'))}: <strong>${taka(boroCost - cost)}</strong></div>` : ''}
      <p class="small muted">${esc(t('calcNote'))}</p>`;
    $('#f-diesel', view).classList.toggle('hidden', s.pump !== 'diesel');
    $('#f-power', view).classList.toggle('hidden', s.pump === 'diesel');
    storage.set('kb_calc', s);
  }

  $('#c-crop', view).addEventListener('change', (e) => { s.crop = e.target.value; calc(); });
  [['#c-land', 'land'], ['#c-hp', 'hp'], ['#c-diesel', 'diesel'], ['#c-power', 'power']].forEach(([id, key]) =>
    $(id, view).addEventListener('input', (e) => { s[key] = e.target.value; calc(); }));
  $$('[data-pump]', view).forEach((b) => b.addEventListener('click', () => {
    s.pump = b.dataset.pump;
    $$('[data-pump]', view).forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
    calc();
  }));
  $$('#conv input', view).forEach((inp) => inp.addEventListener('input', () => {
    const bigha = (Number(inp.value) || 0) / Number(inp.dataset.f);
    $$('#conv input', view).forEach((o) => { if (o !== inp) o.value = +(bigha * Number(o.dataset.f)).toFixed(3); });
  }));
  calc();
}
