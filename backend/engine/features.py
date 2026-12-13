"""
Turn NASA POWER climatology + union attributes into model features.

The formulas deliberately mirror the ones used to build the training datasets
(dataset/code/agent1.py, agent3.py and scripts/train_all_6_models.py) so that
the models see inputs from the same distribution at inference time
(train/serve consistency).
"""

from __future__ import annotations

from typing import Any, Dict, List

DAYS = [31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]

MONSOON = [5, 6, 7, 8]          # Jun–Sep  (flood season, Kharif-2)
DRY_HOT = [1, 2, 3, 4]          # Feb–May  (heat/drought, late Rabi & Kharif-1)
RABI_CRITICAL = [11, 0, 1, 2]   # Dec–Mar  (Rabi root-zone moisture)
STORM = [2, 3, 4]               # Mar–May  (nor'wester / Kalbaishakhi)

SEASON_MONTHS = {"rabi": [10, 11, 0, 1], "kharif1": [2, 3, 4, 5], "kharif2": [6, 7, 8, 9]}

_FLOOD_LAND = {  # elevation_flood_mod, drainage_runoff_rate  (agent1.py)
    "High_Land_Vita": (0.35, 0.90),
    "Medium_High_Land": (0.65, 0.70),
    "Medium_Low_Land": (1.15, 0.35),
    "Char_Alluvial_Land": (1.45, 0.25),
}
_MOISTURE_LAND = {  # elevation_moisture_factor (agent3.py)
    "High_Land_Vita": 0.88, "Medium_High_Land": 0.96, "Char_Alluvial_Land": 0.85, "Medium_Low_Land": 1.08,
}
_PIEDMONT_DISTRICTS = {"dinajpur", "thakurgaon", "panchagarh"}
_TREND_YEARS_GW_DROP_M = 4.2  # BMDA-style 1980→2026 water-table decline used in the dataset


def _clip(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def _mean(values: List[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _irrigation_cost_share(location: Dict[str, Any], district: Dict[str, Any]) -> float:
    raw = str(district.get("historical_irrigation_cost_share", "28%")).replace("%", "")
    try:
        return _clip(float(raw), 12.3, 37.5)
    except ValueError:
        return 28.0


def build_features(location: Dict[str, Any], climate: Dict[str, Any], district: Dict[str, Any]) -> Dict[str, Any]:
    m = climate["monthly"]
    P, T, GR, GT = m["PRECTOTCORR"], m["T2M"], m["GWETROOT"], m["GWETTOP"]
    WS, PS, QV = m["WS2M"], m["PS"], m["QV2M"]
    land = location["land_type"]
    elev = float(location["elevation_m"])
    basin = location.get("river_basin") or ""

    # ---------------- Flood (agent1.py formulas) ----------------
    basin_factor = 1.30 if any(b in basin for b in ("Teesta", "Brahmaputra", "Dharla")) else 0.90
    flood_mod, runoff = _FLOOD_LAND.get(land, _FLOOD_LAND["Medium_High_Land"])
    flood_rows = []
    for i in MONSOON:
        p_day = max(0.0, P[i])
        total = round(p_day * DAYS[i], 1)
        river_idx = min(100.0, round((p_day / 22.0) * 70.0 * basin_factor, 1))
        if total < 80 or land == "High_Land_Vita":
            standing = 0 if total < 400 else 1
        else:
            standing = int(min(28, max(0, round((total / 45.0) * (1.0 - runoff) * flood_mod))))
        flood_rows.append({
            "month": i,
            "Monthly_Total_Rain_mm": total,
            "Precipitation_mm_day": round(p_day, 2),
            "Elevation_m": elev,
            "Standing_Water_Days": standing,
            "River_Water_Level_Index": river_idx,
            "effective_flood_score": round(river_idx * flood_mod, 1),
        })

    # ---------------- Heat & drought ----------------
    drought_rows = [{
        "month": i,
        "Temperature_at_2_Meters_C": round(T[i], 2),
        "Surface_Soil_Wetness_0_to_1": round(GT[i], 3),
        "Precipitation_Corrected_mm_per_day": round(P[i], 2),
        "T2M_MAX": round(m["T2M_MAX"][i], 2),
    } for i in DRY_HOT]

    # ---------------- Soil hydrology (agent3.py formulas) ----------------
    moist_factor = _MOISTURE_LAND.get(land, 0.96)
    base_gw = 6.8 if location["district_id"] in _PIEDMONT_DISTRICTS else 4.9
    irr_share = _irrigation_cost_share(location, district)
    soil_rows = []
    for i in RABI_CRITICAL:
        month_no = i + 1
        shift = 2.8 if month_no in (2, 3, 4, 5) else (-1.5 if month_no in (7, 8, 9) else 0.5)
        soil_rows.append({
            "month": i,
            "Root_Zone_Moisture_Index": round(_clip(GR[i] * moist_factor, 0.12, 0.99), 3),
            "Surface_Soil_Moisture_Index": round(_clip(GT[i] * moist_factor, 0.08, 0.99), 3),
            "Groundwater_Depth_m": round(base_gw + _TREND_YEARS_GW_DROP_M + shift, 2),
            "Irrigation_Cost_Share_Pct": irr_share,
            "Elevation_m": elev,
        })

    # ---------------- Pre-monsoon storms / lodging ----------------
    wind_rows = [{
        "month": i,
        "Surface_Pressure_kPa": round(PS[i], 2),
        "Specific_Humidity_at_2_Meters_g_per_kg": round(QV[i], 2),
        "Wind_Speed_at_2_Meters_m_per_s": round(WS[i], 2),
    } for i in STORM]

    # ---------------- Crop-risk model inputs (train_all_6_models.py) ----------------
    season_moisture = {
        s: round(_clip(_mean([GR[i] for i in idx]) * moist_factor, 0.12, 0.99) * 0.55, 3)
        for s, idx in SEASON_MONTHS.items()
    }
    gw_stress = round(_clip((irr_share - 12.0) / (38.0 - 12.0) * 80.0 + 15.0, 10.0, 95.0), 1)

    return {
        "flood_rows": flood_rows,
        "drought_rows": drought_rows,
        "soil_rows": soil_rows,
        "wind_rows": wind_rows,
        "crop_model": {
            "nasa_rainfall_mm": climate["annual_rain_mm"],
            "nasa_modis_lst_c": round(max(T) + 4.2, 1),
            "season_root_moisture": season_moisture,
            "groundwater_stress": gw_stress,
        },
        "summary": {
            "annual_rain_mm": climate["annual_rain_mm"],
            "monsoon_rain_mm": round(sum(P[i] * DAYS[i] for i in MONSOON), 1),
            "rabi_rain_mm": round(sum(P[i] * DAYS[i] for i in SEASON_MONTHS["rabi"]), 1),
            "hottest_month": max(range(12), key=lambda i: T[i]),
            "hottest_month_t2m_c": round(max(T), 1),
            "hottest_month_tmax_c": round(max(m["T2M_MAX"]), 1),
            "driest_month_soil_wetness": round(min(GT), 2),
            "rabi_root_wetness": round(_mean([GR[i] for i in SEASON_MONTHS["rabi"]]), 2),
            "groundwater_depth_dry_m": max(r["Groundwater_Depth_m"] for r in soil_rows),
            "irrigation_cost_share_pct": irr_share,
            "groundwater_stress_index": gw_stress,
        },
        "monthly": {
            "rain_mm": [round(P[i] * DAYS[i], 1) for i in range(12)],
            "t2m_c": [round(v, 1) for v in T],
            "root_wetness": [round(v, 2) for v in GR],
            "surface_wetness": [round(v, 2) for v in GT],
            "wind_ms": [round(v, 2) for v in WS],
        },
    }
