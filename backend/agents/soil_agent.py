"""Agent 3 – Soil moisture & groundwater (NASA POWER GWETROOT / GWETTOP, SMAP-class hydrology)."""

from __future__ import annotations

from typing import Any, Dict

from .base_agent import BaseAgent, MONTH_BN, MONTH_EN

# Model classes (model3_soil_hydrology.joblib): Critical_Deficit, Moderate_Stress, Optimal, Waterlogged_Saturation
_SEVERITY = {"Optimal": 0, "Moderate_Stress": 1, "Critical_Deficit": 2, "Waterlogged_Saturation": 2}
_FEATURES = ["Root_Zone_Moisture_Index", "Surface_Soil_Moisture_Index", "Groundwater_Depth_m",
             "Irrigation_Cost_Share_Pct", "Elevation_m"]


class SoilAgent(BaseAgent):
    agent_id = "soil"
    name_bn = "মাটির রস ও ভূগর্ভস্থ পানি"
    name_en = "Soil Moisture & Groundwater"
    icon = "💧"
    model_file = "model3_soil_hydrology.joblib"
    data_sources = ["NASA POWER GWETROOT / GWETTOP (GEOS land hydrology, SMAP-class)",
                    "BMDA water-table trend (dataset assumption)"]

    def evaluate(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        rows = ctx["features"]["soil_rows"]
        land = ctx["location"]["land_type"]
        preds = self.predict([{k: r[k] for k in _FEATURES} for r in rows])

        def rule(r):
            rz = r["Root_Zone_Moisture_Index"]
            if rz < 0.32:
                return "Critical_Deficit"
            if rz > 0.85 and land == "Medium_Low_Land":
                return "Waterlogged_Saturation"
            if rz < 0.48:
                return "Moderate_Stress"
            return "Optimal"

        scored = []
        for i, r in enumerate(rows):
            label = preds[i]["label"] if preds else rule(r)
            scored.append((_SEVERITY.get(label, 1), label, r, preds[i] if preds else None))
        sev, label, worst, pred = max(scored, key=lambda x: (x[0], -x[2]["Root_Zone_Moisture_Index"]))
        month = worst["month"]
        root_pct = round(worst["Root_Zone_Moisture_Index"] * 100)
        gw = worst["Groundwater_Depth_m"]
        waterlogged = label == "Waterlogged_Saturation"

        metrics = {
            "critical_month": month,
            "root_zone_wetness_pct": root_pct,
            "surface_wetness_pct": round(worst["Surface_Soil_Moisture_Index"] * 100),
            "groundwater_depth_m": gw,
            "irrigation_cost_share_pct": worst["Irrigation_Cost_Share_Pct"],
            "rabi_mean_root_wetness_pct": round(sum(r["Root_Zone_Moisture_Index"] for r in rows) / len(rows) * 100),
            "class": label,
        }
        if waterlogged:
            title_bn, title_en = "মাটিতে অতিরিক্ত পানি", "Waterlogged soil"
            msg_bn = f"{MONTH_BN[month]} মাসেও মাটির ভেতরে প্রায় {root_pct}% রস থাকে – শিকড় বাতাস পায় না।"
            msg_en = f"Root zone stays about {root_pct}% wet even in {MONTH_EN[month]} – roots lack air."
            adv_bn = "উঁচু বেড বা আইল করে চাষ করুন; ডাল ও সরিষা নিচু জমিতে এড়িয়ে চলুন।"
            adv_en = "Use raised beds; avoid pulses and mustard on low patches."
        elif sev == 2:
            title_bn, title_en = "মাটির রস খুব কম", "Very low soil moisture"
            msg_bn = (f"{MONTH_BN[month]} মাসে শিকড়ের স্তরে রস মাত্র {root_pct}%। "
                      f"শুকনো মৌসুমে পানির স্তর প্রায় {gw:.0f} মিটার নিচে নেমে যায়।")
            msg_en = (f"Root-zone wetness falls to {root_pct}% in {MONTH_EN[month]}; "
                      f"the dry-season water table drops to about {gw:.0f} m.")
            adv_bn = "বোরো ধানের মতো বেশি পানির ফসল বাদ দিন। ডাল বা সরিষা চাষ করলে ভূগর্ভের পানি বাঁচবে।"
            adv_en = "Avoid water-hungry Boro rice. Pulses or mustard protect groundwater."
        elif sev == 1:
            title_bn, title_en = "মাটির রস মাঝারি", "Moderate soil moisture"
            msg_bn = (f"রবি মৌসুমের শেষে ({MONTH_BN[month]}) রস প্রায় {root_pct}% এ নামে। "
                      f"পানির স্তর প্রায় {gw:.0f} মিটার।")
            msg_en = (f"By late Rabi ({MONTH_EN[month]}) root-zone wetness drops to ~{root_pct}%. "
                      f"Water table about {gw:.0f} m.")
            adv_bn = "১–২টি হালকা সেচেই চলে এমন ফসল ভালো। জৈব সার দিয়ে মাটির পানি ধরে রাখার ক্ষমতা বাড়ান।"
            adv_en = "Crops needing 1–2 light irrigations fit best. Add organic matter to hold water."
        else:
            title_bn, title_en = "মাটির রস ভালো", "Good soil moisture"
            msg_bn = f"রবি মৌসুমেও শিকড়ের স্তরে যথেষ্ট রস (প্রায় {root_pct}%) থাকে।"
            msg_en = f"The root zone keeps enough moisture (~{root_pct}%) through Rabi."
            adv_bn = "ফসল চক্রে ডাল রাখলে মাটির স্বাস্থ্য আরও ভালো থাকবে।"
            adv_en = "Keeping a pulse in the rotation will keep the soil healthy."

        return self.report(
            severity=sev, season="rabi", title_bn=title_bn, title_en=title_en,
            message_bn=msg_bn, message_en=msg_en, advice_bn=adv_bn, advice_en=adv_en,
            metrics=metrics, kind="waterlogging" if waterlogged else "moisture_deficit",
            ml=self.ml_block("model3_soil_hydrology", pred, sev if pred else None,
                             "Evaluated for Dec–Mar (critical Rabi months)."),
        )
