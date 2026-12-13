// NASA GIBS satellite layers + union markers (Leaflet loaded only when this page opens).
import { loadHierarchy } from '../api.js';
import { getLang, t } from '../i18n.js';
import { getDraft } from '../store.js';
import { $, $$, esc } from '../ui.js';

const LEAFLET_JS = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js';
const LEAFLET_CSS = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css';
const GIBS = 'https://gibs.earthdata.nasa.gov/wmts/epsg3857/best';

const daysAgo = (n) => { const d = new Date(Date.now() - n * 864e5); return d.toISOString().slice(0, 10); };

// NASA GIBS layers (no API key needed). maxNative = highest zoom NASA renders for that product.
const LAYERS = {
  none: { emoji: '🗺️' },
  truecolor: { emoji: '🛰️', id: 'MODIS_Terra_CorrectedReflectance_TrueColor', ext: 'jpg', matrix: 'GoogleMapsCompatible_Level9', maxNative: 9, date: () => daysAgo(1) },
  ndvi: { emoji: '🌿', id: 'MODIS_Terra_NDVI_8Day', ext: 'png', matrix: 'GoogleMapsCompatible_Level9', maxNative: 9, date: () => daysAgo(12), ramp: 'linear-gradient(90deg,#c9a26b,#e6e08a,#8cc26a,#2c7a2c,#0b4d1c)' },
  smap: { emoji: '💧', id: 'SMAP_L4_Analyzed_Root_Zone_Soil_Moisture', ext: 'png', matrix: 'GoogleMapsCompatible_Level6', maxNative: 6, date: () => daysAgo(4), ramp: 'linear-gradient(90deg,#a0522d,#e8c07a,#b7e1a1,#3aa0d8,#08306b)' },
  rain: { emoji: '🌧️', id: 'IMERG_Precipitation_Rate', ext: 'png', matrix: 'GoogleMapsCompatible_Level6', maxNative: 6, date: () => daysAgo(1), ramp: 'linear-gradient(90deg,#c6f1ff,#3ea2ff,#1f3fff,#8a2be2,#ff2bd1)' },
  lst: { emoji: '🌡️', id: 'MODIS_Terra_Land_Surface_Temp_Day', ext: 'png', matrix: 'GoogleMapsCompatible_Level7', maxNative: 7, date: () => daysAgo(2), ramp: 'linear-gradient(90deg,#2c7bb6,#abd9e9,#ffffbf,#fdae61,#d7191c)' },
};
const LAND_COLORS = { High_Land_Vita: '#2e7d32', Medium_High_Land: '#7cb342', Medium_Low_Land: '#1e88e5', Char_Alluvial_Land: '#c28f2c' };
const LAND_BN = { High_Land_Vita: 'উঁচু জমি (ভিটা)', Medium_High_Land: 'মাঝারি উঁচু', Medium_Low_Land: 'মাঝারি নিচু', Char_Alluvial_Land: 'চরের জমি' };
const LAND_EN = { High_Land_Vita: 'High land', Medium_High_Land: 'Medium-high', Medium_Low_Land: 'Medium-low', Char_Alluvial_Land: 'Char land' };

function loadLeaflet() {
  if (window.L) return Promise.resolve(window.L);
  if (!document.querySelector(`link[href="${LEAFLET_CSS}"]`)) {
    document.head.append(Object.assign(document.createElement('link'), { rel: 'stylesheet', href: LEAFLET_CSS, crossOrigin: '' }));
  }
  return new Promise((resolve, reject) => {
    const s = Object.assign(document.createElement('script'), { src: LEAFLET_JS, crossOrigin: '' });
    s.onload = () => resolve(window.L);
    s.onerror = reject;
    document.head.append(s);
  });
}

export async function render(view, { navigate }) {
  const draft = getDraft();
  view.innerHTML = `
    <h1>🛰️ ${esc(t('mapTitle'))}</h1>
    <p class="muted">${esc(t('mapIntro'))}</p>
    <div class="layer-chips" role="toolbar" aria-label="Layers">
      ${Object.entries(LAYERS).map(([k, l]) => `<button type="button" class="layer-chip" data-layer="${k}" aria-pressed="${k === 'ndvi'}">${l.emoji} ${esc(t(`layer_${k}`))}</button>`).join('')}
    </div>
    <div class="card tight" style="margin-bottom:12px">
      <div class="row">
        <label class="spacer"><span class="sr-only">${esc(t('district'))}</span>
          <select class="input" id="map-district"></select></label>
      </div>
      <div class="legend" id="legend" style="margin-top:10px"></div>
      <div class="notice warn hidden" id="layer-warn" style="margin-top:10px">${esc(t('layerUnavailable'))}</div>
    </div>
    <div class="map-wrap"><div id="map" role="application" aria-label="${esc(t('mapTitle'))}"></div></div>
    <div class="row small" style="margin-top:10px">
      ${Object.keys(LAND_COLORS).map((k) => `<span><span class="risk-dot" style="color:${LAND_COLORS[k]}"></span> ${esc(getLang() === 'en' ? LAND_EN[k] : LAND_BN[k])}</span>`).join('')}
    </div>`;

  let L;
  let hierarchy;
  try {
    [L, hierarchy] = await Promise.all([loadLeaflet(), loadHierarchy()]);
  } catch {
    $('#map', view).innerHTML = `<div class="notice error" style="margin:16px">${esc(t('mapLoadFail'))}</div>`;
    return;
  }
  const nameOf = (o) => (getLang() === 'en' ? o.name_en : o.name_bn);
  const sel = $('#map-district', view);
  const startId = draft.region_id || 'rangpur';
  sel.innerHTML = hierarchy.districts.map((d) => `<option value="${esc(d.id)}" ${d.id === startId ? 'selected' : ''}>${esc(nameOf(d))}</option>`).join('');

  const map = L.map('map', { zoomControl: true, attributionControl: true }).setView([25.75, 89.1], 8);
  const base = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 18, attribution: '© OpenStreetMap',
  }).addTo(map);

  let overlay = null;
  let errors = 0;
  function setLayer(key) {
    $$('.layer-chip', view).forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.layer === key)));
    if (overlay) { map.removeLayer(overlay); overlay = null; }
    $('#layer-warn', view).classList.add('hidden');
    const cfg = LAYERS[key];
    const legend = $('#legend', view);
    if (!cfg.id) { legend.innerHTML = `<span>${esc(t(`legend_${key}`))}</span>`; return; }
    const date = cfg.date();
    errors = 0;
    overlay = L.tileLayer(`${GIBS}/${cfg.id}/default/${date}/${cfg.matrix}/{z}/{y}/{x}.${cfg.ext}`, {
      maxNativeZoom: cfg.maxNative, maxZoom: 14, opacity: key === 'truecolor' ? 1 : 0.75,
      attribution: 'NASA GIBS / EOSDIS', crossOrigin: true,
    });
    overlay.on('tileerror', () => { if (++errors > 6) $('#layer-warn', view).classList.remove('hidden'); });
    overlay.addTo(map);
    legend.innerHTML = cfg.ramp
      ? `<span>${esc(t(`legend_${key}`))}</span><span class="ramp" style="background:${cfg.ramp}"></span><span class="muted">${esc(t('layerDate'))}: ${date}</span>`
      : `<span>${esc(t(`legend_${key}`))}</span><span class="muted">${esc(t('layerDate'))}: ${date}</span>`;
  }

  const markers = L.layerGroup().addTo(map);
  function showDistrict(id) {
    markers.clearLayers();
    const d = hierarchy.districts.find((x) => x.id === id);
    if (!d) return;
    const pts = [];
    d.upazilas.forEach((u) => u.unions.forEach((un) => {
      pts.push([un.lat, un.lon]);
      const m = L.circleMarker([un.lat, un.lon], {
        radius: 8, weight: 2, color: '#fff', fillColor: LAND_COLORS[un.land_type] || '#555', fillOpacity: 0.95,
      });
      const land = getLang() === 'en' ? LAND_EN[un.land_type] : LAND_BN[un.land_type];
      m.bindPopup(`<strong>${esc(nameOf(un))}</strong><br>${esc(nameOf(u))}, ${esc(nameOf(d))}<br>
        <span class="small">${esc(t('landType'))}: ${esc(land || '')}</span><br>
        <button class="btn btn-primary btn-sm" data-advise="${esc(d.id)}|${esc(u.key)}|${esc(un.id)}">${esc(t('adviceHere'))}</button>`);
      m.addTo(markers);
    }));
    if (pts.length) map.fitBounds(pts, { padding: [24, 24] });
  }

  map.on('popupopen', (e) => {
    const btn = e.popup.getElement().querySelector('[data-advise]');
    btn?.addEventListener('click', () => {
      const [dist, upz, uni] = btn.dataset.advise.split('|');
      navigate(`advisor?step=2&district=${encodeURIComponent(dist)}&upazila=${encodeURIComponent(upz)}&union=${encodeURIComponent(uni)}`);
    });
  });

  $$('.layer-chip', view).forEach((b) => b.addEventListener('click', () => setLayer(b.dataset.layer)));
  sel.addEventListener('change', () => showDistrict(sel.value));
  setLayer('ndvi');
  showDistrict(startId);
  setTimeout(() => map.invalidateSize(), 200);

  return () => { map.remove(); base.remove(); };
}
