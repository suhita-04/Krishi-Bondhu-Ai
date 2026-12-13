"""Agent 2 – Heat & Drought (NASA POWER T2M / T2M_MAX / GWETTOP / PRECTOTCORR)."""

from __future__ import annotations

from typing import Any, Dict

from .base_agent import BaseAgent, MONTH_BN, MONTH_EN

_SEVERITY = {"Normal_Thermal_Condition": 0, "Moderate_Thermal_Stress": 1, "Severe_Heat_Drought_Stress": 2}
_FEATURES = ["Temperature_at_2_Meters_C", "Surface_Soil_Wetness_0_to_1", "Precipitation_Corrected_mm_per_day"]


class DroughtAgent(BaseAgent):
    agent_id = "drought"
    name_bn = "তাপ ও খরা"
    name_en = "Heat & Drought"
    icon = "☀️"
    model_file = "model2_thermal_drought.joblib"
    data_sources = ["NASA POWER T2M / T2M_MAX (MERRA-2)", "NASA POWER GWETTOP (GEOS land surface wetness)"]

    def evaluate(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        rows = ctx["features"]["drought_rows"]
        preds = self.predict([{k: r[k] for k in _FEATURES} for r in rows])

        def rule(r):
            t, w = r["Temperature_at_2_Meters_C"], r["Surface_Soil_Wetness_0_to_1"]
            if t > 31.5 and w < 0.28:
                return 2
            if t > 28.0 or w < 0.35:
                return 1
            return 0

        scored = []
        for i, r in enumerate(rows):
            sev = _SEVERITY.get(preds[i]["label"], rule(r)) if preds else rule(r)
            scored.append((sev, r, preds[i] if preds else None))
        worst_sev, worst, worst_pred = max(
            scored, key=lambda x: (x[0], x[1]["Temperature_at_2_Meters_C"] - 10 * x[1]["Surface_Soil_Wetness_0_to_1"]))
        month = worst["month"]
        t_mean = worst["Temperature_at_2_Meters_C"]
        t_max = worst["T2M_MAX"]
        wet = worst["Surface_Soil_Wetness_0_to_1"]

        metrics = {
            "worst_month": month,
            "mean_temp_c": t_mean,
            "max_temp_c": t_max,
            "surface_wetness": wet,
            "rain_mm_day": worst["Precipitation_Corrected_mm_per_day"],
            "dry_season_months_checked": [r["month"] for r in rows],
        }
        if worst_sev == 2:
            title_bn, title_en = "খরা ও গরমের ঝুঁকি বেশি", "High heat & drought risk"
            msg_bn = (f"{MONTH_BN[month]} মাসে দিনের তাপমাত্রা প্রায় {t_max:.0f}°C পর্যন্ত ওঠে "
                      f"এবং মাটির উপরের স্তর খুব শুকনো থাকে।")
            msg_en = (f"In {MONTH_EN[month]} daytime temperature reaches about {t_max:.0f}°C "
                      f"and the topsoil is very dry.")
            adv_bn = "কম পানির ফসল (সরিষা, মসুর, গম) বেছে নিন। সেচ দিন ভোরে বা সন্ধ্যায়, দুপুরে নয়।"
            adv_en = "Choose low-water crops (mustard, lentil, wheat). Irrigate at dawn or dusk, never at noon."
        elif worst_sev == 1:
            title_bn, title_en = "খরা ও গরমের ঝুঁকি মাঝারি", "Moderate heat & drought risk"
            msg_bn = (f"{MONTH_BN[month]} মাসে গড় তাপমাত্রা প্রায় {t_mean:.0f}°C, "
                      f"দুপুরে {t_max:.0f}°C পর্যন্ত। মাটির রস দ্রুত কমে।")
            msg_en = (f"{MONTH_EN[month]} averages about {t_mean:.0f}°C with afternoons near {t_max:.0f}°C; "
                      f"soil moisture drops quickly.")
            adv_bn = "রবি ফসল সময়মতো বুনুন যাতে চৈত্রের গরমের আগেই ঘরে তোলা যায়। মালচিং করুন।"
            adv_en = "Sow Rabi crops on time so they are harvested before the March–April heat. Use mulch."
        else:
            title_bn, title_en = "খরার ঝুঁকি কম", "Low drought risk"
            msg_bn = "শুকনো মৌসুমেও তাপমাত্রা ও মাটির রস ফসলের জন্য সহনীয়।"
            msg_en = "Temperature and topsoil moisture stay within crop-safe limits in the dry season."
            adv_bn = "স্বাভাবিক সেচ ব্যবস্থাপনাই যথেষ্ট।"
            adv_en = "Normal irrigation scheduling is sufficient."

        return self.report(
            severity=worst_sev, season="rabi", title_bn=title_bn, title_en=title_en,
            message_bn=msg_bn, message_en=msg_en, advice_bn=adv_bn, advice_en=adv_en,
            metrics=metrics, kind="drought",
            ml=self.ml_block("model2_thermal_drought", worst_pred, worst_sev if worst_pred else None,
                             "Evaluated for Feb–May; the most stressful month is reported."),
        )
