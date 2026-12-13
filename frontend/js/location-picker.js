// Reusable District → Upazila → Union picker with "use my location".
import { api, findDistrict, findUpazila, loadHierarchy } from './api.js';
import { getLang, pick, t } from './i18n.js';
import { $, esc, icon, toast } from './ui.js';

/**
 * Render into `root`. `value` = {region_id, upazila, union_id}. Calls onChange(newValue) on every change.
 */
export async function mountLocationPicker(root, value, onChange, { showLocate = true } = {}) {
  const h = await loadHierarchy();
  const v = { region_id: value.region_id || '', upazila: value.upazila || '', union_id: value.union_id || '' };
  const name = (o) => (getLang() === 'en' ? o.name_en : o.name_bn);

  function draw() {
    const d = findDistrict(h, v.region_id);
    const u = findUpazila(d, v.upazila);
    root.innerHTML = `
      ${showLocate ? `
      <div class="locate-box">
        <span style="font-size:1.8rem">📍</span>
        <div class="spacer"><strong>${esc(t('useLocation'))}</strong><br><span class="small muted">${esc(t('useLocationHint'))}</span></div>
        <button type="button" class="btn btn-outline btn-sm" data-act="locate">${icon.pin}<span>${esc(t('useLocation'))}</span></button>
      </div>
      <div class="divider-text">${esc(t('orChoose'))}</div>` : ''}
      <span class="field-label">${esc(t('district'))}</span>
      <div class="choices" role="radiogroup" aria-label="${esc(t('district'))}">
        ${h.districts.map((x) => `<button type="button" class="choice" role="radio" aria-checked="${x.id === v.region_id}" data-district="${esc(x.id)}">
          <span class="title">${esc(name(x))}</span></button>`).join('')}
      </div>
      ${d ? `
      <p class="small muted" style="margin:8px 0 14px">${esc(d.aez)} · ${esc(pick(d, 'primary_risk'))}</p>
      <label class="field"><span>${esc(t('upazila'))}</span>
        <select class="input" data-act="upazila">
          <option value="">${esc(t('allUpazila'))}</option>
          ${d.upazilas.map((x) => `<option value="${esc(x.key)}" ${x.key === v.upazila ? 'selected' : ''}>${esc(name(x))}</option>`).join('')}
        </select></label>
      ${u ? `
      <label class="field"><span>${esc(t('union'))}</span>
        <select class="input" data-act="union">
          <option value="">${esc(t('allUnion'))}</option>
          ${u.unions.map((x) => `<option value="${esc(x.id)}" ${x.id === v.union_id ? 'selected' : ''}>${esc(name(x))}</option>`).join('')}
        </select></label>` : ''}` : ''}
    `;
    root.querySelectorAll('[data-district]').forEach((b) => b.addEventListener('click', () => {
      if (v.region_id !== b.dataset.district) { v.region_id = b.dataset.district; v.upazila = ''; v.union_id = ''; }
      draw(); onChange({ ...v });
    }));
    $('[data-act="upazila"]', root)?.addEventListener('change', (e) => { v.upazila = e.target.value; v.union_id = ''; draw(); onChange({ ...v }); });
    $('[data-act="union"]', root)?.addEventListener('change', (e) => { v.union_id = e.target.value; onChange({ ...v }); });
    $('[data-act="locate"]', root)?.addEventListener('click', locate);
  }

  function locate(ev) {
    const btn = ev.currentTarget;
    if (!navigator.geolocation) { toast(t('locDenied'), 'error'); return; }
    btn.disabled = true;
    btn.querySelector('span').textContent = t('locating');
    navigator.geolocation.getCurrentPosition(async (pos) => {
      try {
        const r = await api(`/api/locate?lat=${pos.coords.latitude}&lon=${pos.coords.longitude}`);
        v.region_id = r.district_id; v.upazila = r.upazila_key; v.union_id = r.union_id;
        toast(`${t('locFound')}: ${r.union_name_bn}`, 'success');
        draw(); onChange({ ...v });
      } catch (err) {
        toast(err.message, 'error', 6000);
        draw();
      }
    }, () => { toast(t('locDenied'), 'error'); draw(); }, { enableHighAccuracy: true, timeout: 15000, maximumAge: 600000 });
  }

  draw();
}
