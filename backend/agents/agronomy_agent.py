"""Agent 4 – Crop agronomy: climate-risk of every candidate crop (Random-Forest crop-risk model)."""

from __future__ import annotations

import json
from typing import Any, Dict

from ..core.config import MODELS_DIR
from ..data.crop_profiles import PROFILES, zone_key
from .base_agent import BaseAgent

_CLASSES_BN = ["কম ঝুঁকি", "মাঝারি ঝুঁকি", "বেশি ঝুঁকি"]
_CLASSES_EN = ["Low risk", "Moderate risk", "High risk"]


class AgronomyAgent(BaseAgent):
    agent_id = "agronomy"
    name_bn = "ফসলের উপযোগিতা"
    name_en = "Crop Suitability"
    icon = "🌱"
    model_file = "crop_risk_model.joblib"
    data_sources = ["Crop-risk Random Forest (NASA rain, temperature, root-zone moisture)",
                    "BARI/BRRI crop requirements"]

    def __init__(self) -> None:
        super().__init__()
        try:
            meta = json.loads((MODELS_DIR / "model_metadata.json").read_text(encoding="utf-8"))
            self.encoding = meta.get("crop_encoding", {})
        except Exception:
            self.encoding = {}

    def evaluate(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        cm = ctx["features"]["crop_model"]
        farmer = ctx["farmer"]
        zone = zone_key(ctx["location"]["zone_type"])

        ml_ids = [cid for cid, p in PROFILES.items() if p["ml_trained"] and cid in self.encoding]
        rows = []
        for cid in ml_ids:
            years = farmer["monoculture_years"] if cid == farmer["past_crop"] else 1
            rows.append({
                "crop_id": self.encoding[cid],
                "nasa_rainfall_mm": cm["nasa_rainfall_mm"],
                "nasa_modis_lst_c": cm["nasa_modis_lst_c"],
                "nasa_smap_root_moisture": cm["season_root_moisture"][PROFILES[cid]["season"]],
                "monoculture_years": int(min(5, max(1, years))),
                "groundwater_stress": cm["groundwater_stress"],
            })
        probs = None
        if self.model is not None and rows:
            try:
                import pandas as pd
                frame = pd.DataFrame(rows, columns=list(self.model.feature_names_in_))
                probs = self.model.predict_proba(frame)
                classes = [int(c) for c in self.model.classes_]
            except Exception:
                probs = None

        crops: Dict[str, Dict[str, Any]] = {}
        for cid, prof in PROFILES.items():
            entry = {"crop_id": cid, "zone_suitability": prof["suit"][zone], "ml_used": False}
            if probs is not None and cid in ml_ids:
                p = probs[ml_ids.index(cid)]
                by_class = {c: float(v) for c, v in zip(classes, p)}
                risk_class = max(by_class, key=by_class.get)
                entry.update({
                    "ml_used": True,
                    "success_probability": round(by_class.get(0, 0.0), 3),
                    "risk_class": risk_class,
                    "risk_bn": _CLASSES_BN[risk_class],
                    "risk_en": _CLASSES_EN[risk_class],
                    "confidence_pct": round(max(by_class.values()) * 100, 1),
                })
            else:
                # Not in the model's training set → transparent rule-based estimate.
                entry.update({
                    "success_probability": round(0.30 + 0.45 * prof["suit"][zone], 3),
                    "risk_class": None,
                    "risk_bn": "নিয়মভিত্তিক অনুমান",
                    "risk_en": "Rule-based estimate",
                    "confidence_pct": None,
                })
            crops[cid] = entry

        rabi = sorted((c for c in crops.values() if PROFILES[c["crop_id"]]["season"] == "rabi"),
                      key=lambda c: c["success_probability"], reverse=True)
        best, worst = rabi[0], rabi[-1]
        past = farmer["past_crop"]
        past_entry = crops.get(past)
        severity = 0
        if past_entry and past_entry["success_probability"] < 0.4:
            severity = 2
        elif past_entry and past_entry["success_probability"] < 0.65:
            severity = 1

        bp, wp = PROFILES[best["crop_id"]], PROFILES[worst["crop_id"]]
        msg_bn = (f"আপনার এলাকার আবহাওয়া ও মাটির রসে রবি মৌসুমে {bp['short_bn']} সবচেয়ে নিরাপদ "
                  f"(সফলতার সম্ভাবনা প্রায় {best['success_probability'] * 100:.0f}%), "
                  f"{wp['short_bn']} সবচেয়ে ঝুঁকিপূর্ণ ({worst['success_probability'] * 100:.0f}%)।")
        msg_en = (f"Given your climate and soil moisture, {bp['short_en'].lower()} is the safest Rabi crop "
                  f"(~{best['success_probability'] * 100:.0f}% success) and {wp['short_en'].lower()} the riskiest "
                  f"(~{worst['success_probability'] * 100:.0f}%).")
        if past_entry:
            pp = PROFILES[past]
            msg_bn += f" আপনার আগের ফসল {pp['short_bn']}: {past_entry['success_probability'] * 100:.0f}%।"
            msg_en += f" Your previous crop ({pp['short_en'].lower()}): {past_entry['success_probability'] * 100:.0f}%."

        return self.report(
            severity=severity, season="all",
            title_bn=["আগের ফসলটি এখানে নিরাপদ", "আগের ফসলে কিছুটা ঝুঁকি", "আগের ফসলে ঝুঁকি বেশি"][severity],
            title_en=["Your previous crop suits this area", "Some risk for your previous crop",
                      "High risk for your previous crop"][severity],
            message_bn=msg_bn, message_en=msg_en,
            advice_bn="নিচের তালিকায় প্রতিটি ফসলের সফলতার সম্ভাবনা দেখুন।",
            advice_en="See each crop's success probability in the table below.",
            metrics={"crops": crops, "zone": zone, "inputs": {
                "annual_rain_mm": cm["nasa_rainfall_mm"], "surface_temp_proxy_c": cm["nasa_modis_lst_c"],
                "season_root_moisture_m3m3": cm["season_root_moisture"], "groundwater_stress": cm["groundwater_stress"]}},
            kind="crop_risk",
            ml={"model": "crop_risk_model", "used": probs is not None, "prediction": None,
                "confidence_pct": None, "note_en": "Probabilities for 9 crops the model was trained on; "
                                                   "other crops use a zone-suitability rule."},
        )
