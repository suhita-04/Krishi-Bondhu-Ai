// Advice result: plain-language plan first, expert details last.
import { api, loadCrops } from '../api.js';
import { getLang, num, pick, t, taka } from '../i18n.js';
import { getDraft, state } from '../store.js';
import { $, esc, icon, levelClass, toast } from '../ui.js';
import { isSpeaking, speak, stopSpeaking } from '../voice.js';

const MONTHS_BN = ['জানু', 'ফেব্রু', 'মার্চ', 'এপ্রি', 'মে', 'জুন', 'জুলা', 'আগ', 'সেপ্টে', 'অক্টো', 'নভে', 'ডিসে'];
const MONTHS_EN = ['J', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D'];

function climateChart(monthly) {
  const W = 640; const H = 220; const pad = { l: 36, r: 36, t: 14, b: 28 };
  const rain = monthly.rain_mm; const temp = monthly.t2m_c;
  const maxR = Math.max(...rain, 50); const minT = Math.min(...temp) - 2; const maxT = Math.max(...temp) + 2;
  const bw = (W - pad.l - pad.r) / 12;
  const y = (v) => pad.t + (H - pad.t - pad.b) * (1 - v / maxR);
  const yt = (v) => pad.t + (H - pad.t - pad.b) * (1 - (v - minT) / (maxT - minT));
  const months = getLang() === 'bn' ? MONTHS_BN : MONTHS_EN;
  const bars = rain.map((r, i) => `<rect x="${pad.l + i * bw + 4}" y="${y(r)}" width="${bw - 8}" height="${H - pad.b - y(r)}" rx="4" fill="#2f8fd0" opacity=".8"><title>${months[i]}: ${Math.round(r)} mm</title></rect>`).join('');
  const line = temp.map((v, i) => `${pad.l + i * bw + bw / 2},${yt(v)}`).join(' ');
  const dots = temp.map((v, i) => `<circle cx="${pad.l + i * bw + bw / 2}" cy="${yt(v)}" r="3.5" fill="#d9480f"><title>${months[i]}: ${v}°C</title></circle>`).join('');
  const labels = months.map((m, i) => `<text x="${pad.l + i * bw + bw / 2}" y="${H - 8}" text-anchor="middle">${m}</text>`).join('');
  return `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(t('climateChart'))}">
    <line x1="${pad.l}" x2="${W - pad.r}" y1="${H - pad.b}" y2="${H - pad.b}" stroke="#ccd3cc"/>
    <text x="4" y="${pad.t + 8}">${Math.round(maxR)}</text><text x="4" y="${H - pad.b}">0</text>
    <text x="${W - 30}" y="${pad.t + 8}">${Math.round(maxT)}°</text><text x="${W - 30}" y="${H - pad.b}">${Math.round(minT)}°</text>
    ${bars}<polyline points="${line}" fill="none" stroke="#d9480f" stroke-width="2.5"/>${dots}${labels}</svg>
    <div class="row small"><span><span class="risk-dot" style="color:#2f8fd0"></span> ${esc(t('rain'))}</span>
    <span><span class="risk-dot" style="color:#d9480f"></span> ${esc(t('temp'))}</span></div>`;
}

function seasonCard(s) {
  return `<article class="card season-card" data-season="${esc(s.season)}">
    <span class="pill ${s.season === 'rabi' ? 'mustard' : s.season === 'kharif2' ? 'sky' : 'soil'}">${esc(pick(s, 'season'))} · ${esc(pick(s, 'season_months'))}</span>
    <div class="crop"><span class="emoji" aria-hidden="true">${esc(s.icon)}</span><strong>${esc(pick(s, 'short'))}</strong></div>
    <p class="small muted" style="margin:0 0 8px">${esc(getLang() === 'en' ? s.name_en : s.name_bn)}</p>
    <dl class="kv">
      <dt>${esc(t('sow'))}</dt><dd>${esc(pick(s, 'sow'))}</dd>
      <dt>${esc(t('harvest'))}</dt><dd>${esc(pick(s, 'harvest'))}</dd>
      <dt>${esc(t('duration'))}</dt><dd>${num(s.duration_days)} ${esc(t('days'))}</dd>
      <dt>${esc(t('water'))}</dt><dd>${num(s.water_req_mm)} ${esc(t('mm'))}</dd>
      <dt>${esc(t('profitPerBigha'))}</dt><dd>${taka(s.economics.profit_per_bigha)}</dd>
    </dl>
    <ul class="reasons small">${s.reasons.filter((r) => r.k !== 'profit').slice(0, 3).map((r) => `<li>${esc(pick(r))}</li>`).join('')}</ul>
  </article>`;
}

function riskCard(a) {
  const lvl = levelClass(a.level);
  return `<article class="card risk-card ${lvl}">
    <div class="row between"><h3 style="margin:0">${esc(a.icon)} ${esc(pick(a, 'name'))}</h3>
      <span class="risk-badge ${lvl}"><span class="risk-dot"></span>${esc(t(`level_${a.level}`))}</span></div>
    <p style="margin:8px 0 0"><strong>${esc(pick(a, 'title'))}${getLang() === 'bn' ? '।' : '.'}</strong> ${esc(pick(a, 'message'))}</p>
    <div class="advice">${esc(pick(a, 'advice'))}</div>
  </article>`;
}

function impactTiles(impact, crops) {
  const tiles = [];
  const saved = impact.irrigation_cost_saved_bdt;
  tiles.push(`<div class="card impact"><div class="emoji">💧</div>
    <div class="value ${saved < 0 ? 'neg' : ''}">${taka(Math.abs(saved))}</div><div class="label">${esc(t(saved >= 0 ? 'irrSaved' : 'irrMore'))}</div></div>`);
  const pc = impact.profit_change_bdt;
  tiles.push(`<div class="card impact"><div class="emoji">${pc >= 0 ? '📈' : '📉'}</div>
    <div class="value ${pc < 0 ? 'neg' : ''}">${taka(Math.abs(pc))}</div><div class="label">${esc(t(pc >= 0 ? 'profitUp' : 'profitDown'))}</div></div>`);
  if (impact.rabi_water_saved_pct !== null && impact.rabi_water_saved_pct > 0) {
    tiles.push(`<div class="card impact"><div class="emoji">🚰</div>
      <div class="value">${num(Math.round(impact.rabi_water_saved_pct))}%</div><div class="label">${esc(t('waterLess'))}</div></div>`);
  }
  if (impact.urea_equivalent_kg_per_bigha > 0) {
    tiles.push(`<div class="card impact"><div class="emoji">🌱</div>
      <div class="value">${num(impact.urea_equivalent_kg_per_bigha)} ${esc(t('kg'))}</div><div class="label">${esc(t('nitrogenUnit'))}</div></div>`);
  }
  const base = impact.baseline_crops.map((id) => (crops.byId[id] ? pick(crops.byId[id], 'short') : id)).join(' + ');
  return `<p class="muted small">${esc(t('yourMoneyNote', { land: num(impact.land_area_bigha), base }))}</p>
    <div class="grid grid-4">${tiles.join('')}</div>`;
}

function compareTable(result, crops) {
  const agro = result.agents.agronomy.metrics.crops;
  const econ = result.agents.economics.metrics.crops;
  const chosen = new Set(result.plan.sequence.map((s) => s.id));
  const rows = result.plan.scoring.ranked.rabi.map((r) => {
    const c = crops.byId[r.crop_id]; const a = agro[r.crop_id]; const e = econ[r.crop_id];
    const pct = Math.round(a.success_probability * 100);
    return `<tr class="${chosen.has(r.crop_id) ? 'highlight' : ''}">
      <td>${esc(c.icon)} ${esc(pick(c, 'short'))}</td>
      <td><div class="row" style="gap:8px;flex-wrap:nowrap"><div class="bar"><span style="width:${pct}%"></span></div>${num(pct)}%${a.ml_used ? '' : ` <span class="muted small">(${esc(t('ruleBased'))})</span>`}</div></td>
      <td>${taka(e.profit_per_bigha)}</td><td>${num(c.water_req_mm)} ${esc(t('mm'))}</td></tr>`;
  }).join('');
  return `<div class="table-wrap"><table class="data"><thead><tr>
    <th>${esc(t('crop'))}</th><th>${esc(t('success'))}</th><th>${esc(t('profitPerBigha'))}</th><th>${esc(t('water'))}</th>
    </tr></thead><tbody>${rows}</tbody></table></div>`;
}

function expertSection(result) {
  const lin = result.data_lineage;
  const agents = Object.values(result.agents);
  const w = result.plan.scoring.weights;
  return `<details class="expert"><summary>🔬 ${esc(t('expert'))}</summary><div class="inner stack">
    <h3>${esc(t('climateChart'))}</h3>${climateChart(result.climate.monthly)}
    <h3>${esc(t('aiAgents'))}</h3>
    <div class="table-wrap"><table class="data"><thead><tr><th>Agent</th><th>${esc(t('model'))}</th><th>${esc(t('prediction'))}</th><th>%</th></tr></thead>
    <tbody>${agents.map((a) => `<tr><td>${esc(a.icon)} ${esc(pick(a, 'name'))}</td><td>${esc(a.ml.model)}</td>
      <td>${esc(a.ml.used ? (a.ml.prediction ?? '✓') : 'rule')}</td><td>${a.ml.confidence_pct != null ? num(a.ml.confidence_pct) : '–'}</td></tr>`).join('')}</tbody></table></div>
    <h3>${esc(t('scoreWeights'))}</h3>
    <p class="small">${Object.entries(w).map(([k, v]) => `${esc(k)}: ${num(v * 100)}%`).join(' · ')}</p>
    <h3>${esc(t('dataSource'))}</h3>
    <p class="small">${esc(pick(lin, 'source'))}. ${esc(lin.provider)}. ${esc(lin.climatology_period || '')}.
      Grid ${esc(lin.grid_cell.lat)}°N, ${esc(lin.grid_cell.lon)}°E.
      ${lin.estimated_parameters.length ? `Estimated (not from NASA response): ${esc(lin.estimated_parameters.join(', '))}.` : ''}
      ${lin.bundled_reference ? `Nearest bundled point: ${esc(lin.bundled_reference.name)} (${esc(lin.bundled_reference.distance_km)} km).` : ''}</p>
    <p class="small muted">Models were trained on rule-generated labels from NASA-derived features; scores rank options and are not field-validated yield forecasts.
      <a href="/api/models-metadata" target="_blank" rel="noopener">Model cards</a></p>
  </div></details>`;
}

export async function render(view, { navigate }) {
  const result = state.lastResult;
  if (!result) {
    view.innerHTML = `<div class="card empty"><div class="emoji">🌾</div><p>${esc(t('noResult'))}</p>
      <a class="btn btn-primary" href="#/advisor">${esc(t('heroCta'))}</a></div>`;
    return;
  }
  const crops = await loadCrops();
  const plan = result.plan; const loc = result.location; const main = plan.main_crop;
  const place = [loc.union_name_bn && (getLang() === 'en' ? loc.union_name_en : loc.union_name_bn),
    getLang() === 'en' ? loc.upazila_name_en : loc.upazila_name_bn,
    getLang() === 'en' ? loc.district_name_en : loc.district_name_bn].filter(Boolean).join(', ');
  const risks = ['flood', 'drought', 'soil', 'soil_fatigue'].map((k) => result.agents[k]);
  const past = crops.byId[result.query.past_crop];

  view.innerHTML = `
    <div class="row between no-print">
      <h1 style="margin:0">${esc(t('resTitle'))}</h1>
      <a class="btn btn-ghost btn-sm" href="#/advisor?step=1">${icon.arrowL} ${esc(t('newAdvice'))}</a>
    </div>
    <div class="row small" style="margin:8px 0 14px">
      <span class="pill">📍 ${esc(place)}</span>
      <span class="pill soil">${esc(t('instead'))}: ${esc(past ? pick(past, 'short') : '')} · ${num(result.query.land_area_bigha)} ${esc(t('bigha'))}</span>
      <span class="pill mustard">${esc(t('goal'))}: ${esc(pick(plan, 'priority'))}</span>
      <span class="pill sky">🛰️ ${esc(pick(result.data_lineage, 'source'))}</span>
    </div>

    <section class="card result-hero">
      <div class="crop-big"><span class="emoji" aria-hidden="true">${esc(main.icon)}</span>
        <div class="headline">${esc(pick(plan, 'headline'))}</div></div>
      <ul class="reasons">${main.reasons.map((r) => `<li>${esc(pick(r))}</li>`).join('')}</ul>
      <p class="small"><strong>${esc(t('sow'))}:</strong> ${esc(pick(main, 'sow'))} · <strong>${esc(t('harvest'))}:</strong> ${esc(pick(main, 'harvest'))}</p>
      <div class="row no-print">
        <button class="btn btn-primary" id="btn-listen" type="button">${icon.speaker}<span>${esc(t('listen'))}</span></button>
        ${state.user
          ? (result.saved_analysis_id ? `<span class="pill">✓ ${esc(t('saved'))}</span>` : `<button class="btn btn-outline" id="btn-save" type="button">${icon.save}${esc(t('saveToFarms'))}</button>`)
          : `<a class="btn btn-outline" href="#/login?next=result">${icon.save}${esc(t('loginToSave'))}</a>`}
        <button class="btn btn-ghost" id="btn-print" type="button">${icon.print}${esc(t('print'))}</button>
      </div>
    </section>

    <div class="section-title"><span class="emoji">📅</span><h2>${esc(t('yearPlan'))}</h2></div>
    <div class="timeline">${plan.sequence.map(seasonCard).join('')}</div>

    <div class="section-title"><span class="emoji">💰</span><h2>${esc(t('yourMoney'))}</h2></div>
    ${impactTiles(plan.impact, crops)}

    <div class="section-title"><span class="emoji">✅</span><h2>${esc(t('nowTodo'))}</h2></div>
    <div class="card"><ol class="checklist">${plan.next_steps.map((s) => `<li>${esc(pick(s))}</li>`).join('')}</ol></div>

    <div class="section-title"><span class="emoji">⚠️</span><h2>${esc(t('areaRisks'))}</h2></div>
    <div class="grid grid-2">${risks.map(riskCard).join('')}</div>

    ${plan.alternatives.length ? `
    <div class="section-title"><span class="emoji">🔁</span><h2>${esc(t('otherOptions'))}</h2></div>
    <div class="grid grid-3">${plan.alternatives.map((a) => `<div class="card">
      <div class="row"><span style="font-size:2rem">${esc(a.icon)}</span><div><strong>${esc(pick(a, 'short'))}</strong><br>
      <span class="small muted">${esc(t('profitPerBigha'))}: ${taka(a.economics.profit_per_bigha)} · ${num(a.water_req_mm)} ${esc(t('mm'))}</span></div></div>
      <ul class="reasons small">${a.reasons.map((r) => `<li>${esc(pick(r))}</li>`).join('')}</ul></div>`).join('')}</div>` : ''}

    <div class="section-title"><span class="emoji">📊</span><h2>${esc(t('compareAll'))}</h2></div>
    <div class="card">${compareTable(result, crops)}</div>

    <div class="card hidden" id="sat-card" style="margin-top:16px">
      <h3>🛰️ ${esc(t('satImage'))}</h3>
      <img class="sat-img" id="sat-img" alt="${esc(t('satImage'))}" loading="lazy">
    </div>

    <div style="margin-top:16px">${expertSection(result)}</div>
    <p class="small muted center" style="margin-top:14px">${esc(t('confidence'))}: <strong>${esc(t(`conf_${plan.confidence}`))}</strong></p>
  `;

  // Listen
  const listenBtn = $('#btn-listen', view);
  listenBtn.addEventListener('click', () => {
    if (isSpeaking()) { stopSpeaking(); listenBtn.innerHTML = `${icon.speaker}<span>${esc(t('listen'))}</span>`; return; }
    listenBtn.innerHTML = `${icon.stop}<span>${esc(t('stop'))}</span>`;
    const sentences = [pick(plan, 'headline'), ...main.reasons.map((r) => pick(r)),
      ...plan.next_steps.slice(0, 2).map((s) => pick(s))];
    speak(sentences, () => { listenBtn.innerHTML = `${icon.speaker}<span>${esc(t('listen'))}</span>`; });
  });
  $('#btn-print', view).addEventListener('click', () => window.print());
  const saveBtn = $('#btn-save', view);
  saveBtn?.addEventListener('click', async () => {
    saveBtn.disabled = true;
    try {
      const draft = getDraft();
      const saved = await api('/api/analyze', { method: 'POST', body: { ...result.query, farm_id: draft.farm_id || null, save: true } });
      result.saved_analysis_id = saved.saved_analysis_id;
      toast(t('saved'), 'success');
      saveBtn.replaceWith(Object.assign(document.createElement('span'), { className: 'pill', textContent: `✓ ${t('saved')}` }));
    } catch (err) { toast(err.message, 'error'); saveBtn.disabled = false; }
  });

  // NASA Landsat image via our server proxy (hidden if unavailable).
  const img = $('#sat-img', view);
  img.addEventListener('load', () => $('#sat-card', view)?.classList.remove('hidden'));
  img.addEventListener('error', () => $('#sat-card', view)?.remove());
  if (state.config?.nasa_imagery_enabled) {
    img.src = `/api/nasa/imagery?lat=${encodeURIComponent(loc.lat)}&lon=${encodeURIComponent(loc.lon)}`;
  } else {
    $('#sat-card', view)?.remove();
  }

  return () => stopSpeaking();
}
