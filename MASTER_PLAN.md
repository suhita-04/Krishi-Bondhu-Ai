# Krishi Bondhu AI — Project Summary
**NASA Space Apps Challenge 2026 · Field Shift: Adapting Farms with NASA Data · Team Nokkhotro**

## Scope
Rangpur Division, Bangladesh — 8 districts, 58 upazilas, 536 unions.

## NASA data
* **NASA POWER** monthly climatology (2001–2025) per union grid cell: PRECTOTCORR (GPM IMERG-corrected rain),
  T2M / T2M_MAX / TS, GWETROOT / GWETTOP (GEOS land hydrology, SMAP-class), WS2M / PS / QV2M.
* **NASA GIBS** map layers: MODIS true colour, MODIS NDVI 8-day, SMAP L4 root-zone moisture, IMERG rain rate, MODIS LST.
* **api.nasa.gov Earth imagery** (Landsat) via a server-side proxy (API key never reaches the browser).

## 6 + 1 agents
1. Rain & Flood (model 1) 2. Heat & Drought (model 2) 3. Soil Moisture & Groundwater (model 3)
4. Crop Suitability (crop-risk model) 5. Cost & Profit (model 5) 6. Soil Fatigue & Storms (model 6)
7. Master Rotation Agent — transparent weighted scoring by the farmer's goal, risk penalties, rotation and calendar checks.

## Honest model statement
Models were trained on rule-generated labels from NASA-derived features; accuracies reflect rule fidelity, not field validation.

## Impact shown to each farmer (computed for their own land)
Irrigation cost saved, profit change vs. current pattern, Rabi water saved, nitrogen added by legumes (urea equivalent).
