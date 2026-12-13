"""Agent 1 – Rainfall & Flood (NASA GPM IMERG via NASA POWER PRECTOTCORR)."""

from __future__ import annotations

from typing import Any, Dict

from .base_agent import BaseAgent, MONTH_BN, MONTH_EN

_SEVERITY = {"Low_Flood_free": 0, "Moderate_Flood_Risk": 1, "High_Flash_Flood_Risk": 2}
_FEATURES = ["Monthly_Total_Rain_mm", "Precipitation_mm_day", "Elevation_m",
             "Standing_Water_Days", "River_Water_Level_Index"]


class FloodAgent(BaseAgent):
    agent_id = "flood"
    name_bn = "বৃষ্টি ও বন্যা"
    name_en = "Rain & Flood"
    icon = "🌧️"
    model_file = "model1_flood_risk.joblib"
    data_sources = ["NASA POWER PRECTOTCORR (GPM IMERG–corrected MERRA-2)", "Union elevation & land type"]

    def evaluate(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        rows = ctx["features"]["flood_rows"]
        loc = ctx["location"]
        preds = self.predict([{k: r[k] for k in _FEATURES} for r in rows])

        # Rule label identical to the dataset definition – used when the model is unavailable.
        def rule(r):
            if r["effective_flood_score"] >= 70 or r["Standing_Water_Days"] >= 10:
                return 2
            if r["effective_flood_score"] >= 42 or r["Standing_Water_Days"] >= 4:
                return 1
            return 0

        per_month = []
        for idx, r in enumerate(rows):
            sev = _SEVERITY.get(preds[idx]["label"], rule(r)) if preds else rule(r)
            per_month.append((sev, r, preds[idx] if preds else None))
        worst_sev, worst, worst_pred = max(per_month, key=lambda x: (x[0], x[1]["Monthly_Total_Rain_mm"]))
        month = worst["month"]

        metrics = {
            "peak_month": month,
            "peak_month_rain_mm": worst["Monthly_Total_Rain_mm"],
            "peak_daily_rain_mm": worst["Precipitation_mm_day"],
            "standing_water_days": worst["Standing_Water_Days"],
            "river_level_index": worst["River_Water_Level_Index"],
            "monsoon_rain_mm": ctx["features"]["summary"]["monsoon_rain_mm"],
            "land_type": loc["land_type"],
            "elevation_m": loc["elevation_m"],
        }
        land_bn = loc["land_type_bn"]
        if worst_sev == 2:
            title_bn, title_en = "বন্যার ঝুঁকি বেশি", "High flood risk"
            msg_bn = (f"{MONTH_BN[month]} মাসে প্রায় {worst['Monthly_Total_Rain_mm']:.0f} মিমি বৃষ্টি হয়। "
                      f"আপনার জমিতে ({land_bn}) প্রায় {worst['Standing_Water_Days']} দিন পানি জমে থাকতে পারে।")
            msg_en = (f"About {worst['Monthly_Total_Rain_mm']:.0f} mm of rain falls in {MONTH_EN[month]}. "
                      f"Water may stand on your {loc['land_type_en'].lower()} for ~{worst['Standing_Water_Days']} days.")
            adv_bn = "আমন মৌসুমে বন্যা-সহনশীল ধান (ব্রি ধান ৫১/৫২) লাগান। বীজতলা উঁচু জায়গায় করুন।"
            adv_en = "Grow flood-tolerant Aman (BRRI dhan 51/52) and raise seedbeds on high ground."
        elif worst_sev == 1:
            title_bn, title_en = "বন্যার ঝুঁকি মাঝারি", "Moderate flood risk"
            msg_bn = (f"বর্ষায় ({MONTH_BN[month]}) মাঝে মাঝে জমিতে পানি জমতে পারে "
                      f"(প্রায় {worst['Standing_Water_Days']} দিন)।")
            msg_en = (f"Temporary waterlogging is possible in the monsoon ({MONTH_EN[month]}), "
                      f"about {worst['Standing_Water_Days']} days.")
            adv_bn = "জমির নালা পরিষ্কার রাখুন; আমন রোপণের পর পানি বের হওয়ার পথ রাখুন।"
            adv_en = "Keep drainage channels clean and leave an outlet after Aman transplanting."
        else:
            title_bn, title_en = "বন্যার ঝুঁকি কম", "Low flood risk"
            msg_bn = f"আপনার জমি ({land_bn}) থেকে বর্ষার পানি সহজে নেমে যায়।"
            msg_en = f"Monsoon water drains quickly from your {loc['land_type_en'].lower()}."
            adv_bn = "সাধারণ আমন ধান নিরাপদে চাষ করতে পারেন।"
            adv_en = "Regular Aman rice can be grown safely."

        return self.report(
            severity=worst_sev, season="kharif2", title_bn=title_bn, title_en=title_en,
            message_bn=msg_bn, message_en=msg_en, advice_bn=adv_bn, advice_en=adv_en,
            metrics=metrics, kind="flood",
            ml=self.ml_block("model1_flood_risk", worst_pred, worst_sev if worst_pred else None,
                             "Evaluated for each monsoon month (Jun–Sep); worst month reported."),
        )
