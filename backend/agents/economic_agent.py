"""Agent 5 – Farm economics: cost, income and profit for every candidate crop on the farmer's land."""

from __future__ import annotations

from typing import Any, Dict

from ..data.crop_profiles import BIGHA_PER_HECTARE, KG_PER_MAUND, PROFILES
from .base_agent import BaseAgent

_FEATURES = ["Market_Price_BDT_per_kg", "Expected_Yield_kg_per_ha", "Irrigation_Cost_BDT_per_ha",
             "Total_Production_Cost_BDT_per_ha", "Gross_Revenue_BDT_per_ha", "Profit_Margin_Percent"]


class EconomicAgent(BaseAgent):
    agent_id = "economics"
    name_bn = "খরচ ও লাভ"
    name_en = "Cost & Profit"
    icon = "💰"
    model_file = "model5_crop_economics.joblib"
    data_sources = ["DAE / DAM typical input costs and farm-gate prices", "Crop-economics Random Forest"]

    def evaluate(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        farmer = ctx["farmer"]
        land = float(farmer["land_area_bigha"])
        gw_depth = ctx["features"]["summary"]["groundwater_depth_dry_m"]
        # Deeper water table → more pumping hours. +4% per metre beyond 8 m (shallow tube-well limit).
        pump_factor = round(1.0 + max(0.0, gw_depth - 8.0) * 0.04, 3)

        crops: Dict[str, Dict[str, Any]] = {}
        rows, ids = [], []
        for cid, p in PROFILES.items():
            irrigation = round(p["irrigation_cost_bdt"] * pump_factor)
            cost = p["input_cost_per_bigha_bdt"] + irrigation
            revenue = p["revenue_per_bigha_bdt"]
            profit = revenue - cost
            crops[cid] = {
                "crop_id": cid,
                "irrigation_cost_per_bigha": irrigation,
                "total_cost_per_bigha": cost,
                "revenue_per_bigha": revenue,
                "profit_per_bigha": profit,
                "profit_total": round(profit * land),
                "cost_total": round(cost * land),
                "water_mm": p["water_req_mm"],
            }
            price_kg = p["market_price_per_mound_bdt"] / KG_PER_MAUND
            yield_ha = p["expected_yield_mound_per_bigha"] * KG_PER_MAUND * BIGHA_PER_HECTARE
            gross_ha = price_kg * yield_ha
            cost_ha = cost * BIGHA_PER_HECTARE
            rows.append({
                "Market_Price_BDT_per_kg": price_kg, "Expected_Yield_kg_per_ha": yield_ha,
                "Irrigation_Cost_BDT_per_ha": irrigation * BIGHA_PER_HECTARE,
                "Total_Production_Cost_BDT_per_ha": cost_ha, "Gross_Revenue_BDT_per_ha": gross_ha,
                "Profit_Margin_Percent": round((gross_ha - cost_ha) / gross_ha * 100, 1) if gross_ha else 0.0,
            })
            ids.append(cid)

        preds = self.predict(rows)
        if preds:
            for cid, pr in zip(ids, preds):
                crops[cid]["market_rank"] = pr["label"]
                crops[cid]["market_rank_confidence_pct"] = pr["confidence_pct"]

        past = farmer["past_crop"]
        past_row = crops.get(past, crops["boro_rice"])
        best = max((c for c in crops.values() if PROFILES[c["crop_id"]]["season"] == "rabi"),
                   key=lambda c: c["profit_per_bigha"])
        bp = PROFILES[best["crop_id"]]
        pp = PROFILES.get(past, PROFILES["boro_rice"])
        msg_bn = (f"{land:g} বিঘা জমিতে {pp['short_bn']} চাষে খরচ প্রায় ৳{past_row['cost_total']:,}, "
                  f"লাভ প্রায় ৳{past_row['profit_total']:,}। রবি মৌসুমে সবচেয়ে বেশি লাভ {bp['short_bn']}-এ "
                  f"(প্রায় ৳{best['profit_total']:,})।")
        msg_en = (f"On {land:g} bigha, {pp['short_en'].lower()} costs about ৳{past_row['cost_total']:,} and earns "
                  f"about ৳{past_row['profit_total']:,} profit. The most profitable Rabi crop is "
                  f"{bp['short_en'].lower()} (≈৳{best['profit_total']:,}).")
        return self.report(
            severity=0, season="all", title_bn="খরচ ও লাভের হিসাব", title_en="Cost & profit",
            message_bn=msg_bn, message_en=msg_en,
            advice_bn="দাম ও খরচ বাজারভেদে বদলায় – স্থানীয় কৃষি অফিস থেকে মিলিয়ে নিন।",
            advice_en="Prices and costs vary by market – confirm with your local agriculture office.",
            metrics={"crops": crops, "land_area_bigha": land, "pump_cost_factor": pump_factor,
                     "groundwater_depth_dry_m": gw_depth},
            kind="economics",
            ml={"model": "model5_crop_economics", "used": bool(preds), "prediction": None, "confidence_pct": None,
                "note_en": "Ranks each crop's market suitability (Top_Recommended_Zone / Standard_Zone)."},
        )
