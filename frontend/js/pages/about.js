// How the advice is made: NASA datasets, the 6+1 agents, limits, team.
import { getLang, t } from '../i18n.js';
import { esc } from '../ui.js';

const DATA = [
  { e: '🌧️', bn: ['বৃষ্টিপাত', 'NASA POWER PRECTOTCORR — GPM IMERG দিয়ে সংশোধিত MERRA-2 বৃষ্টি। বন্যা ও সেচের হিসাবে ব্যবহার হয়।'],
    en: ['Rainfall', 'NASA POWER PRECTOTCORR — MERRA-2 precipitation bias-corrected with GPM IMERG. Used for flood and irrigation estimates.'] },
  { e: '🌡️', bn: ['তাপমাত্রা', 'NASA POWER T2M / T2M_MAX / TS (MERRA-2) — খরা ও গরমের চাপ বোঝায়।'],
    en: ['Temperature', 'NASA POWER T2M / T2M_MAX / TS (MERRA-2) — heat and drought stress.'] },
  { e: '💧', bn: ['মাটির রস', 'NASA POWER GWETROOT ও GWETTOP — GEOS ভূমি জলবিজ্ঞান মডেল (SMAP-এর মতো মূল-স্তর ও উপরিস্তরের আর্দ্রতা)।'],
    en: ['Soil moisture', 'NASA POWER GWETROOT & GWETTOP — GEOS land hydrology (SMAP-class root-zone and surface wetness).'] },
  { e: '🌬️', bn: ['বাতাস ও চাপ', 'NASA POWER WS2M, PS, QV2M — কালবৈশাখীতে ফসল হেলে পড়ার ঝুঁকি।'],
    en: ['Wind & pressure', 'NASA POWER WS2M, PS, QV2M — nor\'wester lodging risk.'] },
  { e: '🛰️', bn: ['স্যাটেলাইট মানচিত্র', 'NASA GIBS — MODIS আসল রঙ, NDVI সবুজতা, SMAP মাটির রস, IMERG বৃষ্টি ও MODIS ভূমির তাপমাত্রা।'],
    en: ['Satellite map', 'NASA GIBS — MODIS true colour, NDVI greenness, SMAP soil moisture, IMERG rain and MODIS land temperature.'] },
  { e: '📷', bn: ['জমির ছবি', 'api.nasa.gov Earth imagery (Landsat) — সার্ভারের মাধ্যমে, কী কখনো ব্রাউজারে যায় না।'],
    en: ['Farm image', 'api.nasa.gov Earth imagery (Landsat) — fetched by our server; the key never reaches the browser.'] },
];

const AGENTS = {
  bn: [['🌧️ বৃষ্টি ও বন্যা', 'বর্ষার প্রতিটি মাসে জমির ধরন ও নদী অববাহিকা মিলিয়ে জলাবদ্ধতা হিসাব করে।'],
    ['☀️ তাপ ও খরা', 'ফেব্রুয়ারি–মে মাসের তাপ ও মাটির উপরের রস দেখে খরার ঝুঁকি বলে।'],
    ['💧 মাটির রস', 'রবি মৌসুমের শিকড়-স্তরের রস ও ভূগর্ভস্থ পানির স্তর দেখে।'],
    ['🌱 ফসলের উপযোগিতা', '৯টি প্রধান ফসলের জন্য প্রশিক্ষিত Random Forest মডেল দিয়ে সফলতার সম্ভাবনা।'],
    ['💰 খরচ ও লাভ', 'আপনার জমির মাপ ও পানির স্তর অনুযায়ী প্রতিটি ফসলের খরচ-লাভ।'],
    ['🪱 মাটির ক্লান্তি ও ঝড়', 'একই ফসল কত বছর হচ্ছে ও কালবৈশাখীর ঝুঁকি।'],
    ['🧠 মাস্টার পরিকল্পনাকারী', 'সবার মতামত, আপনার লক্ষ্য ও ঝুঁকি মিলিয়ে সারা বছরের ফসল চক্র বানায় — প্রতিটি স্কোর খোলাখুলি দেখানো হয়।']],
  en: [['🌧️ Rain & Flood', 'Estimates waterlogging for each monsoon month from rain, land type and river basin.'],
    ['☀️ Heat & Drought', 'Rates drought risk from Feb–May heat and topsoil wetness.'],
    ['💧 Soil Moisture', 'Checks Rabi root-zone moisture and the dry-season water table.'],
    ['🌱 Crop Suitability', 'Random-Forest success probability for 9 major crops.'],
    ['💰 Cost & Profit', 'Cost and profit of every crop for your land size and water-table depth.'],
    ['🪱 Soil Fatigue & Storms', 'Monoculture years and nor\'wester storm risk.'],
    ['🧠 Master Planner', 'Combines every report with your goal into a full-year rotation — every score is shown openly.']],
};

export async function render(view) {
  const L = getLang();
  view.innerHTML = `
    <h1>🛰️ ${esc(t('aboutTitle'))}</h1>
    <div class="card"><p>${L === 'en'
      ? 'Krishi Bondhu AI turns 25 years of NASA climate observations for your exact union into a simple crop plan. Six specialist AI agents each study one risk, and a master agent weighs them against your own goal.'
      : 'কৃষি বন্ধু AI আপনার ইউনিয়নের ২৫ বছরের নাসা জলবায়ু তথ্যকে সহজ ফসল পরিকল্পনায় রূপ দেয়। ছয়টি বিশেষজ্ঞ এআই এজেন্ট আলাদা আলাদা ঝুঁকি দেখে, আর একটি মাস্টার এজেন্ট আপনার লক্ষ্য অনুযায়ী সব মিলিয়ে সিদ্ধান্ত দেয়।'}</p></div>

    <div class="section-title"><span class="emoji">📡</span><h2>${L === 'en' ? 'NASA data we use' : 'যে নাসা তথ্য ব্যবহার করি'}</h2></div>
    <div class="grid grid-2">${DATA.map((d) => `<div class="card feature"><span class="emoji">${d.e}</span><div><h3>${esc(d[L][0])}</h3><p class="muted" style="margin:0">${esc(d[L][1])}</p></div></div>`).join('')}</div>

    <div class="section-title"><span class="emoji">🤖</span><h2>${L === 'en' ? 'The 6 + 1 AI agents' : '৬ + ১ এআই এজেন্ট'}</h2></div>
    <div class="card"><ul class="reasons">${AGENTS[L].map(([a, b]) => `<li><strong>${esc(a)}</strong> — ${esc(b)}</li>`).join('')}</ul></div>

    <div class="section-title"><span class="emoji">⚖️</span><h2>${L === 'en' ? 'Honest limits' : 'সীমাবদ্ধতা (সৎভাবে)'}</h2></div>
    <div class="card notice warn"><ul style="margin:0;padding-left:20px">
      ${(L === 'en' ? [
        'Climate inputs are 2001–2025 monthly averages, not a weather forecast for this week.',
        'The models were trained on labels produced by documented agronomic rules from NASA-derived data; they rank options but are not field-validated yield forecasts.',
        'Prices and costs are typical DAE/DAM figures and change by market and year.',
        'Union names in the current dataset are numbered placeholders until the official BBS list is added.',
        'Always confirm with your Upazila Agriculture Officer or call 16123.',
      ] : [
        'জলবায়ু তথ্য ২০০১–২০২৫ সালের মাসিক গড় — এটি এই সপ্তাহের আবহাওয়ার পূর্বাভাস নয়।',
        'মডেলগুলো নাসা-ভিত্তিক তথ্য থেকে কৃষি নিয়ম অনুযায়ী তৈরি লেবেলে প্রশিক্ষিত; এগুলো বিকল্পগুলোর তুলনা করে, মাঠ-পরীক্ষিত ফলনের পূর্বাভাস নয়।',
        'দাম ও খরচ কৃষি বিভাগের প্রচলিত হিসাব — বাজার ও বছরভেদে বদলায়।',
        'বর্তমান ডেটাসেটে ইউনিয়নের নাম নম্বর দিয়ে দেওয়া — সরকারি BBS তালিকা যুক্ত হলে আসল নাম দেখাবে।',
        'চূড়ান্ত সিদ্ধান্তের আগে উপজেলা কৃষি কর্মকর্তার সাথে কথা বলুন বা ১৬১২৩-এ ফোন করুন।',
      ]).map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div>

    <div class="section-title"><span class="emoji">👥</span><h2>Team Nokkhotro</h2></div>
    <div class="card center"><img src="assets/team-nokkhotro.png" alt="Team Nokkhotro" style="max-width:220px;margin:0 auto 10px" loading="lazy">
      <p class="muted">NASA International Space Apps Challenge 2026 · Field Shift: Adapting Farms with NASA Data</p>
      <p class="small"><a href="/api/docs" target="_blank" rel="noopener">API docs</a> · <a href="/api/models-metadata" target="_blank" rel="noopener">Model cards</a></p></div>`;
}
