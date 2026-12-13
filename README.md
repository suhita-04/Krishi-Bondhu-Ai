# 🌾 Krishi Bondhu AI (কৃষি বন্ধু AI)
### Climate-smart crop rotation advice for farmers of Rangpur Division — powered by NASA Earth observations

[![Live](https://img.shields.io/badge/Live-krishi--bondhu--ai.onrender.com-00C7B7?style=for-the-badge&logo=render&logoColor=white)](https://krishi-bondhu-ai.onrender.com/)
![NASA Space Apps 2026](https://img.shields.io/badge/NASA%20Space%20Apps-2026-0B3D91?style=for-the-badge&logo=nasa&logoColor=white)

> **NASA International Space Apps Challenge 2026 · Field Shift: Adapting Farms with NASA Data · Team Nokkhotro**

A farmer picks their union, tells us what they grew last year and what they care about most
(save water · healthy soil · more profit). In about a second they get — in plain Bangla, with a 🔊 *listen* button —

* **what to plant this Rabi season and why**, plus a full-year plan (Rabi → Kharif-1 → Aman),
* **money in taka** for their own land size: irrigation saved, profit change, free nitrogen from pulses,
* **risk cards** for flood, heat/drought, soil moisture and soil fatigue with a concrete action for each,
* **what to do right now** for the current month, and the Krishi Call Centre (16123).

---

## ✨ What's in the app

| Page | What the farmer gets |
|---|---|
| **হোম / Home** | One big “get free advice” button, how it works, helpline |
| **পরামর্শ / Advice** | 3-step wizard: location (or GPS → nearest union) → last crop, years, land in bigha → goal |
| **ফলাফল / Result** | Headline + reasons, year plan, money tiles, “do this now”, risk cards, alternatives, crop comparison, expert details (climate chart, model outputs, scoring weights, data lineage), print |
| **মানচিত্র / Map** | Live NASA GIBS layers (MODIS true colour, NDVI, SMAP soil moisture, IMERG rain, MODIS land temperature) + all 536 unions; tap a union → advice |
| **সেচ হিসাব / Irrigation** | Water, pump hours, diesel/electricity and cost per crop; bigha ↔ decimal ↔ acre ↔ hectare converter |
| **আমার জমি / My farms** | Sign-up with mobile number, save up to 20 farms, one-tap advice, history |
| **নাসা তথ্য / About** | Which NASA data is used, how the agents work, honest limitations |

Design: Bangla-first (one tap to English), mobile-first with a bottom tab bar, 52 px+ touch targets, large-text (A+) mode,
high contrast for outdoor use, Bangla digits, text-to-speech, works on slow connections (no CSS framework, map library loaded only on the map page), installable as a PWA.

---

## 🧠 How the advice is made

```
union lat/lon ─▶ NASA POWER climatology (2001–2025, MERRA-2 / GPM-corrected rain / GEOS land hydrology)
                 │  cached per 0.5° grid cell, offline fallback to bundled real NASA response
                 ▼
         feature builder (same formulas as the training datasets → train/serve consistency)
                 ▼
 ┌────────────┬──────────────┬──────────────┬──────────────┬──────────────┬──────────────────┐
 │ 🌧️ Flood   │ ☀️ Drought   │ 💧 Soil      │ 🌱 Crop risk │ 💰 Economics │ 🪱 Fatigue/storm │  ← 6 specialist agents
 │ model 1    │ model 2      │ model 3      │ crop model   │ model 5      │ model 6          │    (Random Forests)
 └────────────┴──────────────┴──────────────┴──────────────┴──────────────┴──────────────────┘
                 ▼
         🧠 Master Rotation Agent — scores every crop per season:
            Σ weight(goal) × {water, profit, soil benefit, success probability, zone suitability}
            − risk penalties (drought, moisture, waterlogging, flood, storm) − repeat-crop penalty
            + calendar feasibility check (all three crops must fit in one year)
```

Every number that drives a decision is returned in `plan.scoring`, so the advice is fully explainable.

### Honest notes on the ML models
The six forests were trained on labels produced by documented agronomic/hydrological rules applied to NASA-derived features
(see `dataset/code/` and `scripts/train_all_6_models.py`). Their high accuracy therefore measures how faithfully they reproduce
those rules — **not** field-validated yield or flood forecasts. The app says this openly (`/api/models-metadata`, About page).
Next step for real validation: compare against BBS district yield statistics and BWDB flood records.

---

## 🚀 Run locally

```bash
git clone https://github.com/suhita-04/Krishi-Bondhu-Ai.git
cd Krishi-Bondhu-Ai
python -m venv .venv
.venv\Scripts\activate            # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt

copy .env.example .env             # macOS/Linux: cp .env.example .env
# open .env and set NASA_API_KEY and JWT_SECRET

uvicorn backend.main:app --reload  # → http://127.0.0.1:8000   (API docs: /api/docs)
```

Optional, once, with internet: `python scripts/fetch_nasa_power_cache.py` downloads NASA POWER data for every grid cell
of Rangpur Division into `backend/data/nasa_power_cache/` (public data — commit it so the deployed app never depends on NASA being reachable).

### Tests
```bash
pip install -r requirements-dev.txt
python -m pytest            # 38 tests: decision engine, validation, auth, privacy, security headers, NASA client
```

---

## 🔐 Secrets & security

| Secret | Where it lives | Never… |
|---|---|---|
| `NASA_API_KEY` | `.env` locally, Render dashboard in production | …in git, in the browser, or in logs (the server proxies `/api/nasa/imagery`) |
| `JWT_SECRET` | `.env` locally, auto-generated by Render (`generateValue`) | …in git |

* `.env` is in `.gitignore`; CI fails if a `.env` file is ever committed. Only `.env.example` (no values) is in the repo.
* If a key is ever pushed by mistake: revoke it at api.nasa.gov, create a new one, and rewrite history (`git filter-repo`).
* Accounts: Bangladeshi mobile number + password, **scrypt** password hashing, session JWT in an **httpOnly, SameSite=Lax** cookie
  (Secure in production), token version for “sign out everywhere” on password change, login rate limiting, constant-time checks.
* Origin check on every state-changing API call, strict input validation (Pydantic, `extra="forbid"`),
  CSP / X-Frame-Options / nosniff / HSTS headers, all API text escaped before rendering.

---

## ☁️ Deploy on Render

`render.yaml` is ready: Python 3.12, health check `/api/health`, `APP_ENV=production`, `COOKIE_SECURE=true`,
`JWT_SECRET` auto-generated. After the first deploy, open **Dashboard → Environment** and paste `NASA_API_KEY`.

> Render's free plan has an ephemeral disk: the SQLite user database resets on every redeploy.
> For real users attach a Render Disk and set `DATABASE_PATH=/var/data/app.db`.

Docker: `docker build -t krishi-bondhu . && docker run --env-file .env -p 8000:8000 krishi-bondhu`

---

## 🔌 API

| Method | Path | |
|---|---|---|
| POST | `/api/analyze` | Full advice (body: `region_id`, `upazila?`, `union_id?`, `past_crop`, `monoculture_years`, `land_area_bigha`, `priority`, `farm_id?`, `save?`) |
| GET | `/api/hierarchy`, `/api/districts`, `/api/crops`, `/api/locate?lat&lon` | Reference data |
| POST | `/api/auth/signup`, `/api/auth/login`, `/api/auth/logout`, `/api/auth/change-password` | Accounts |
| GET/PATCH/DELETE | `/api/auth/me` | Profile |
| GET/POST/PUT/DELETE | `/api/farms[/{id}]` | Saved farms |
| GET/DELETE | `/api/analyses[/{id}]` | Advice history |
| GET | `/api/nasa/imagery?lat&lon` | Landsat image proxy (key stays on server) |
| GET | `/api/health`, `/api/models-metadata` | Status & model cards |

Interactive docs: `/api/docs`.

---

## 📂 Project structure

```
backend/
  main.py                 FastAPI app, security middleware, static frontend
  core/                   config (.env), SQLite, password hashing / sessions / rate limits
  api/                    auth, advisor (analyze, farms, history), reference + NASA proxy, schemas
  services/               NASA POWER client + cache, NASA imagery proxy, location hierarchy
  engine/                 feature builder + pipeline
  agents/                 6 specialist agents + master rotation agent
  data/                   districts, crops, crop profiles, union hierarchy, bundled NASA responses
  models/                 trained .joblib models + metadata
frontend/                 index.html, css/app.css, js/ (ES modules, no build step), assets/
tests/                    pytest suite
scripts/                  training scripts, NASA cache downloader, hierarchy generator
dataset/                  1980–2026 union-level datasets and generator code
```

### Known data gaps
* Union names in `rangpur_hierarchy.json` are numbered placeholders (e.g. “বিরল - ১ নং ইউনিয়ন”). Drop the official BBS list
  into `backend/data/union_names.csv` (`union_id,name_en,name_bn`) and the app uses it automatically.
* Crop prices/costs are typical DAE/DAM values; update `backend/data/crop_database.py` each season.

---

## 👥 Meet Team Nokkhotro

<p align="center">
  <img src="frontend/assets/team-nokkhotro.png" alt="Team Nokkhotro Roster" width="700" style="border-radius: 12px; box-shadow: 0 4px 20px rgba(0,0,0,0.15);" />
</p>

We are **Team Nokkhotro (টিম নক্ষত্র)**, passionate technologists, data scientists, and storytellers dedicated to solving real-world challenges through open space data:

| Team Member | Role & Specialization | GitHub / Handle | Contribution Focus |
| :--- | :--- | :--- | :--- |
| **S. H. M. Irfan** | **Team Lead, Geospatial & NASA Data Analyst** | [@s.h.m.irfan](https://github.com/s.h.m.irfan) | Project leadership, NASA Earth Science data pipeline (SMAP, Landsat, ECOSTRESS, GPM), telemetry calibration |
| **Nasor Hidar** | **Systems Architect & Data Fusion Engineer** | [@nasorhidar](https://github.com/nasorhidar) | System architecture design, multimodal data fusion pipeline, responsive UI infrastructure |
| **Arafat Mostofa Alif** | **AI Agent Architect & Developer** | [@arafat98](https://github.com/arafat98) | AI agent architecture, intent processing algorithms, multilingual agricultural advisory logic |
| **Md Monjurul Islam** | **AI Agent & Backend Developer** | [@mdmonjurulislam](https://github.com/mdmonjurulislam) | Voice assistant conversational flows, speech synthesis integration, backend logic |
| **Saad Ahmed** | **Backend Systems Developer** | [@challenger10031](https://github.com/challenger10031) | Precision irrigation mathematics engine, pump fuel/power consumption modeling, data algorithms |
| **Suhita Srutee** | **Storyteller & Frontend Developer** | [@suhita_04](https://github.com/suhita-04) | Farmer-first UX/UI design, bilingual voice/text storytelling, accessibility standards, repository management |

---

## 🏛️ Acknowledgements & Open Science

- **NASA Space Apps Challenge**: For inspiring student innovators worldwide to develop solutions for global sustainability using Earth observation.
- **NASA Earth Science Division**: For providing free, unrestricted, open-access telemetry from **SMAP**, **ECOSTRESS**, **GPM**, and **POWER**.
- **United States Geological Survey (USGS)**: For over 50 years of continuous **Landsat** multi-spectral Earth monitoring.
- **Department of Agricultural Extension (DAE), Bangladesh**: For agronomic benchmarks, crop calendar standards, and the **16123** national advisory helpline.
- **Bangladesh Meteorological Department (BMD)** & **BWDB**: For regional meteorological and hydrologic observations.

---

## 📄 License & Terms of Use

**Copyright © 2026 Team Nokkhotro (টিম নক্ষত্র). All Rights Reserved.**

> [!IMPORTANT]
> **Restricted License & Permission-Only Notice**:
> This project, including but not limited to its software source code, user interfaces, 6+1 multi-agent AI architecture, algorithms, and all **$1,913,624$ harmonized multi-decadal geospatial and agro-economic dataset records ($1980\text{--}2026$)**, is the proprietary intellectual property of **Team Nokkhotro**.
>
> **Other users, researchers, institutions, or commercial entities may ONLY use, reproduce, modify, distribute, or deploy this project, its code, or its associated datasets with the EXPLICIT PRIOR WRITTEN PERMISSION OF THE AUTHORS (Team Nokkhotro).**

### Terms & Conditions:
1. **Authorized Usage Only**: No individual or organization may copy, redistribute, sublicense, train external commercial models, or deploy this software or its datasets without prior written authorization from the authors.
2. **Permission & Research Inquiries**: To request permission for academic research, government agricultural extension programs, or non-profit pilot deployments, please contact the authors through the [official project repository](https://github.com/suhita-04/Krishi-Bondhu-Ai) or via the GitHub handles listed in the [Meet Team Nokkhotro](#-meet-team-nokkhotro) section.
3. **Mandatory Attribution**: In all cases where written permission is formally granted, appropriate credit, full author attribution to Team Nokkhotro, and adherence to original NASA Open Science data citations must be prominently maintained.
4. **No Unauthorized Re-hosting or Scraping**: Mirroring, scraping, or public re-distribution of the $1.91\text{ million}$ harmonized dataset records without written author consent is strictly prohibited.

<p align="center">
  <em>“কৃষক বাঁচলে বাঁচবে দেশ — নাসা স্যাটেলাইটে নতুন বেশ।”</em><br/>
  <strong>Made with ❤️ by Team Nokkhotro for Farmers Everywhere.</strong>
</p>
