"""Agent 6 – Soil fatigue (monoculture) & storm/lodging risk (NASA POWER WS2M / PS / QV2M)."""

from __future__ import annotations

from typing import Any, Dict

from ..data.crop_profiles import PROFILES
from .base_agent import BaseAgent, MONTH_BN, MONTH_EN

_WIND_SEVERITY = {"Low_Wind_Safe": 0, "Moderate_Wind_Shear": 1, "High_Wind_Squall_Lodging_Risk": 2}
_FEATURES = ["Surface_Pressure_kPa", "Specific_Humidity_at_2_Meters_g_per_kg", "Wind_Speed_at_2_Meters_m_per_s"]


class DegradationAgent(BaseAgent):
    agent_id = "soil_fatigue"
    name_bn = "মাটির ক্লান্তি ও ঝড়"
    name_en = "Soil Fatigue & Storms"
    icon = "🪱"
    model_file = "model6_atmospheric_wind.joblib"
    data_sources = ["Farmer's cropping history", "NASA POWER WS2M / PS / QV2M (MERRA-2)"]

    def evaluate(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        farmer = ctx["farmer"]
        years = int(farmer["monoculture_years"])
        past = PROFILES.get(farmer["past_crop"], PROFILES["boro_rice"])

        # ---- storm / lodging (Mar–May) ----
        rows = ctx["features"]["wind_rows"]
        preds = self.predict([{k: r[k] for k in _FEATURES} for r in rows])

        def wind_rule(r):
            w, p = r["Wind_Speed_at_2_Meters_m_per_s"], r["Surface_Pressure_kPa"]
            return 2 if (w >= 2.6 or p < 99.8) else (1 if w >= 1.8 else 0)

        wind_scored = []
        for i, r in enumerate(rows):
            sev = _WIND_SEVERITY.get(preds[i]["label"], wind_rule(r)) if preds else wind_rule(r)
            wind_scored.append((sev, r, preds[i] if preds else None))
        wind_sev, wind_row, wind_pred = max(wind_scored, key=lambda x: (x[0], x[1]["Wind_Speed_at_2_Meters_m_per_s"]))

        # ---- soil fatigue from monoculture ----
        fatigue_sev = 2 if years >= 4 else (1 if years >= 2 else 0)
        if past["family"] == "rice" and years >= 3:
            fatigue_sev = 2  # rice–rice systems build a hardpan and deplete organic matter fastest
        pest_index = min(95, 10 + years * 15 + (10 if past["family"] in ("rice", "solanaceae") else 0))

        severity = fatigue_sev
        metrics = {
            "past_crop": past["id"],
            "monoculture_years": years,
            "fatigue_level": ["low", "moderate", "high"][fatigue_sev],
            "pest_disease_pressure_index": pest_index,
            "storm_month": wind_row["month"],
            "storm_wind_ms": wind_row["Wind_Speed_at_2_Meters_m_per_s"],
            "storm_level": ["low", "moderate", "high"][wind_sev],
            "storm_severity": wind_sev,
        }
        crop_bn, crop_en = past["short_bn"], past["short_en"]
        if fatigue_sev == 2:
            title_bn, title_en = "মাটি ক্লান্ত – ফসল বদলানো জরুরি", "Soil is fatigued – rotate now"
            msg_bn = (f"টানা {years} বছর {crop_bn} চাষে মাটির জৈব পদার্থ কমেছে, "
                      f"রোগ-পোকার চাপ বেড়েছে (সূচক {pest_index}/১০০)।")
            msg_en = (f"{years} straight years of {crop_en.lower()} have drained organic matter and raised "
                      f"pest/disease pressure (index {pest_index}/100).")
            adv_bn = "এ বছর অন্তত একটি মৌসুমে ডাল জাতীয় ফসল (মুগ/মসুর/মাসকলাই) দিন।"
            adv_en = "Grow a pulse (mungbean/lentil/blackgram) in at least one season this year."
        elif fatigue_sev == 1:
            title_bn, title_en = "মাটির ক্লান্তি শুরু হয়েছে", "Early soil fatigue"
            msg_bn = f"{years} বছর একই ফসল ({crop_bn}) চাষে মাটির পুষ্টির ভারসাম্য কমছে।"
            msg_en = f"{years} years of the same crop ({crop_en.lower()}) is unbalancing soil nutrients."
            adv_bn = "পরের মৌসুমে ভিন্ন পরিবারের ফসল দিন।"
            adv_en = "Switch to a crop from a different family next season."
        else:
            title_bn, title_en = "মাটির অবস্থা ভালো", "Soil fatigue low"
            msg_bn = "আপনি ফসল বদলিয়ে চাষ করছেন – এটা মাটির জন্য ভালো।"
            msg_en = "You already rotate crops – good for the soil."
            adv_bn = "এভাবেই ফসল চক্র চালিয়ে যান।"
            adv_en = "Keep rotating."

        if wind_sev == 2:
            msg_bn += f" {MONTH_BN[wind_row['month']]} মাসে কালবৈশাখী ঝড়ে লম্বা ফসল হেলে পড়ার ঝুঁকি আছে।"
            msg_en += f" Nor'wester storms in {MONTH_EN[wind_row['month']]} can flatten tall crops."
        return self.report(
            severity=severity, season="all", title_bn=title_bn, title_en=title_en,
            message_bn=msg_bn, message_en=msg_en, advice_bn=adv_bn, advice_en=adv_en,
            metrics=metrics, kind="fatigue",
            ml=self.ml_block("model6_atmospheric_wind", wind_pred, wind_sev if wind_pred else None,
                             "Model scores pre-monsoon storm/lodging risk (Mar–May)."),
        )
