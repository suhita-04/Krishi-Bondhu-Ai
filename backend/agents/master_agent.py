"""
Agent 7 – Master Rotation Agent.

Combines all specialist reports into one yearly plan (Rabi → Kharif-1 → Kharif-2).
Each candidate crop is scored on five transparent components, weighted by the
farmer's goal, and then penalised by the risks the specialists found:

    score = Σ weight·component  −  risk penalties  −  rotation penalty

Every number that drives the choice is returned in `scoring`, so the
recommendation can always be explained to the farmer and to judges.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from .base_agent import bn_digits
from ..data.crop_profiles import BIGHA_PER_HECTARE, PROFILES, SEASONS, candidates_for, public_profile, zone_key

WEIGHTS = {
    "water_saving": {"water": 0.35, "profit": 0.10, "soil": 0.15, "success": 0.20, "zone": 0.20},
    "soil_health": {"water": 0.15, "profit": 0.10, "soil": 0.35, "success": 0.20, "zone": 0.20},
    "max_profit": {"water": 0.10, "profit": 0.40, "soil": 0.05, "success": 0.25, "zone": 0.20},
}
PRIORITY_BN = {"water_saving": "পানি ও সেচ খরচ বাঁচানো", "soil_health": "মাটির স্বাস্থ্য ভালো রাখা",
               "max_profit": "বেশি লাভ"}
PRIORITY_EN = {"water_saving": "Save water & irrigation cost", "soil_health": "Improve soil health",
               "max_profit": "Maximise profit"}
MAX_YEAR_DAYS = 335  # three crops + land preparation must fit in one year
BD_TZ = timezone(timedelta(hours=6))


_BN_VOWEL_SIGNS = set("ািীুূৃেৈোৌ")


def _gen(word: str) -> str:
    """Bangla genitive: আলু → আলুর, গম → গমের, সরিষা → সরিষার."""
    w = word.strip()
    if w.endswith(")"):
        w = w[: w.rfind("(")].strip() or w
    if w[-1] in _BN_VOWEL_SIGNS:
        return f"{w}র"
    if w[-1] in "অআইঈউঊএঐওঔ":
        return f"{w}য়ের"
    return f"{w}ের"


def _bn_num(value: Any) -> str:
    return str(value).translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))


class MasterRotationAgent:
    agent_id = "master"
    name_bn = "মাস্টার পরিকল্পনাকারী"
    name_en = "Master Rotation Planner"

    # ------------------------------------------------------------ scoring
    def _score(self, cid: str, season: str, farmer: Dict[str, Any], reports: Dict[str, Any],
               zone: str, profit_range: Tuple[float, float], has_legume: bool = False) -> Dict[str, Any]:
        p = PROFILES[cid]
        econ = reports["economics"]["metrics"]["crops"][cid]
        agro = reports["agronomy"]["metrics"]["crops"][cid]
        w = WEIGHTS[farmer["priority"]]

        water_frac = min(1.0, p["water_req_mm"] / 1300.0)
        # Monsoon crops are mostly rain-fed, so their water need costs the farmer (and the aquifer) little.
        water_score = 1.0 - water_frac * (0.3 if season == "kharif2" else 1.0)
        if p["legume"]:
            soil_score = 0.6 if has_legume else 1.0  # diminishing return once the rotation has a pulse
        elif p["family"] == "rice":
            soil_score = 0.0
        else:
            soil_score = 0.5 if p["root_depth_cm"] >= 80 else 0.25
        lo, hi = profit_range
        comp = {
            "water": round(water_score, 3),
            "profit": round((econ["profit_per_bigha"] - lo) / (hi - lo), 3) if hi > lo else 0.5,
            "soil": soil_score,
            "success": agro["success_probability"],
            "zone": p["suit"][zone],
        }
        base = sum(w[k] * comp[k] for k in w)

        penalties: Dict[str, float] = {}
        drought, soil, flood = reports["drought"], reports["soil"], reports["flood"]
        storm_sev = reports["soil_fatigue"]["metrics"]["storm_severity"]
        if season in ("rabi", "kharif1") and drought["severity"]:
            penalties["drought"] = 0.15 * drought["severity"] * water_frac
        if season == "rabi":
            if soil["kind"] == "moisture_deficit" and soil["severity"]:
                penalties["soil_moisture"] = 0.12 * soil["severity"] * water_frac
            elif soil["kind"] == "waterlogging":
                penalties["waterlogging"] = 0.20 * soil["severity"] * p["waterlog_sensitivity"]
        if season == "kharif2":
            if flood["severity"]:
                penalties["flood"] = 0.22 * flood["severity"] * p["waterlog_sensitivity"]
            elif cid == "aman_rice_submergence":
                penalties["no_flood_need"] = 0.08  # longer duration, not needed on flood-free land
        if storm_sev and (season == "kharif1" or p["harvest_en"].startswith(("Apr", "Mar"))):
            penalties["storm"] = 0.05 * storm_sev * p["lodging_sensitivity"]

        past = PROFILES.get(farmer["past_crop"])
        years = farmer["monoculture_years"]
        if cid == farmer["past_crop"]:
            penalties["same_as_last_year"] = 0.10 + 0.05 * min(years, 5)
        elif past and past["family"] == p["family"] and past["season"] == season and years >= 2:
            penalties["same_family"] = 0.06

        total = base - sum(penalties.values())
        return {"crop_id": cid, "score": round(total, 4), "base": round(base, 4),
                "components": comp, "penalties": {k: round(v, 4) for k, v in penalties.items()}}

    def _rank(self, season: str, farmer, reports, zone, has_legume: bool = False) -> List[Dict[str, Any]]:
        ids = candidates_for(season)
        econ = reports["economics"]["metrics"]["crops"]
        profits = [econ[c]["profit_per_bigha"] for c in ids]
        rng = (min(profits), max(profits))
        ranked = [self._score(c, season, farmer, reports, zone, rng, has_legume) for c in ids]
        return sorted(ranked, key=lambda r: r["score"], reverse=True)

    # ------------------------------------------------------------ reasons
    def _reasons(self, cid: str, season: str, scored: Dict[str, Any], farmer, reports) -> List[Dict[str, str]]:
        p = PROFILES[cid]
        econ = reports["economics"]["metrics"]["crops"][cid]
        agro = reports["agronomy"]["metrics"]["crops"][cid]
        out: List[Dict[str, str]] = []
        past = PROFILES.get(farmer["past_crop"])

        if season == "kharif2" and cid == "aman_rice_submergence" and reports["flood"]["severity"]:
            out.append({"k": "flood", "bn": "বন্যায় ১০–১৫ দিন পানির নিচে থাকলেও এই ধান বেঁচে থাকে।",
                        "en": "Survives 10–15 days fully under flood water."})
        if p["water_req_mm"] <= 500 and past and past["water_req_mm"] >= 900 and past["season"] == season:
            saved = round((1 - p["water_req_mm"] / past["water_req_mm"]) * 100)
            out.append({"k": "water", "bn": f"{_gen(past['short_bn'])} চেয়ে প্রায় {_bn_num(saved)}% কম পানি লাগে।",
                        "en": f"Needs about {saved}% less water than {past['short_en'].lower()}."})
        elif p["water_req_mm"] <= 450:
            out.append({"k": "water", "bn": f"কম পানির ফসল – মাত্র প্রায় {_bn_num(p['water_req_mm'])} মিমি।",
                        "en": f"Low-water crop – only about {p['water_req_mm']} mm."})
        if p["legume"]:
            out.append({"k": "legume", "bn": f"ডাল জাতীয় ফসল – মাটিতে প্রায় {_bn_num(p['n_fixed'])} কেজি/হেক্টর নাইট্রোজেন যোগ করে।",
                        "en": f"A legume – adds roughly {p['n_fixed']} kg/ha of nitrogen to the soil."})
        elif p["root_depth_cm"] >= 80 and season == "rabi":
            out.append({"k": "root", "bn": "গভীর শিকড় মাটির শক্ত স্তর (হার্ডপ্যান) ভাঙতে সাহায্য করে।",
                        "en": "Deep roots help break the compacted plough pan."})
        if econ["profit_per_bigha"] > 0:
            profit_txt = f"{econ['profit_per_bigha']:,}"
            out.append({"k": "profit", "bn": f"বিঘাপ্রতি সম্ভাব্য লাভ প্রায় ৳{profit_txt}।",
                        "en": f"Expected profit about ৳{econ['profit_per_bigha']:,} per bigha."})
        if agro["ml_used"]:
            out.append({"k": "success", "bn": f"আপনার এলাকার আবহাওয়ায় সফলতার সম্ভাবনা প্রায় {_bn_num(round(agro['success_probability'] * 100))}%।",
                        "en": f"About {round(agro['success_probability'] * 100)}% chance of success in your local climate."})
        if past and cid != past["id"] and farmer["monoculture_years"] >= 2 and past["season"] == season:
            out.append({"k": "rotation", "bn": f"টানা {_bn_num(farmer['monoculture_years'])} বছরের {past['short_bn']} চক্র ভেঙে রোগ-পোকা কমাবে।",
                        "en": f"Breaks the {farmer['monoculture_years']}-year {past['short_en'].lower()} cycle, cutting pests and disease."})
        for r in out:
            r["bn"] = bn_digits(r["bn"])
        return out[:4]

    # ------------------------------------------------------------ helpers
    @staticmethod
    def _now_steps(sequence: List[Dict[str, Any]], reports) -> List[Dict[str, str]]:
        month = datetime.now(BD_TZ).month
        by_season = {s["season"]: s for s in sequence}
        rabi = by_season["rabi"]
        k1 = by_season.get("kharif1")
        k2 = by_season["kharif2"]
        steps: List[Dict[str, str]] = []
        if month in (10, 11, 12):
            steps.append({"bn": f"এখনই {_gen(rabi['short_bn'])} বীজ/চারা জোগাড় করুন – বপনের সময়: {rabi['sow_bn']}।",
                          "en": f"Arrange {rabi['short_en'].lower()} seed now – sowing window: {rabi['sow_en']}."})
            steps.append({"bn": "জমি চাষের আগে মাটি পরীক্ষা করিয়ে সুষম সার দিন (উপজেলা কৃষি অফিসে বিনামূল্যে)।",
                          "en": "Test your soil before ploughing and apply balanced fertiliser (free at the upazila agriculture office)."})
        elif month in (1, 2):
            steps.append({"bn": f"{rabi['short_bn']} ফসলের পরিচর্যা করুন; প্রয়োজনে ভোরে হালকা সেচ দিন।",
                          "en": f"Care for the {rabi['short_en'].lower()} crop; give light irrigation at dawn if needed."})
            if k1:
                steps.append({"bn": f"মার্চের জন্য {_gen(k1['short_bn'])} বীজ সংগ্রহ করে রাখুন।",
                              "en": f"Get {k1['short_en'].lower()} seed ready for March."})
        elif month in (3, 4, 5):
            if k1:
                steps.append({"bn": f"রবি ফসল তোলার পরপরই {k1['short_bn']} বুনুন ({k1['sow_bn']})।",
                              "en": f"Sow {k1['short_en'].lower()} right after the Rabi harvest ({k1['sow_en']})."})
            steps.append({"bn": "কালবৈশাখীর আগে পাকা ফসল দ্রুত ঘরে তুলুন।",
                          "en": "Harvest mature crops quickly before nor'wester storms."})
        else:
            steps.append({"bn": f"{_gen(k2['short_bn'])} বীজতলা তৈরি করুন – রোপণ: {k2['sow_bn']}।",
                          "en": f"Prepare the {k2['short_en'].lower()} seedbed – transplanting: {k2['sow_en']}."})
            if reports["flood"]["severity"]:
                steps.append({"bn": "বীজতলা উঁচু জায়গায় করুন যাতে বন্যায় নষ্ট না হয়।",
                              "en": "Raise the seedbed on high ground so floods cannot destroy it."})
        steps.append({"bn": "যেকোনো পরামর্শে কৃষি কল সেন্টারে ফোন করুন: ১৬১২৩ (বিনামূল্যে)।",
                      "en": "For any help call the Krishi Call Centre: 16123 (free)."})
        return steps

    def _headline(self, rabi_id: str, farmer, reports) -> Tuple[str, str]:
        p = PROFILES[rabi_id]
        past = PROFILES.get(farmer["past_crop"])
        risks_bn, risks_en = [], []
        for key in ("drought", "soil", "flood"):
            r = reports[key]
            if r["severity"] >= 1:
                risks_bn.append(r["title_bn"])
                risks_en.append(r["title_en"].lower())
        if past and past["id"] != rabi_id and past["season"] == "rabi":
            head_bn = f"এই রবি মৌসুমে {_gen(past['short_bn'])} বদলে {p['short_bn']} চাষ করুন।"
            head_en = f"This Rabi season, grow {p['short_en'].lower()} instead of {past['short_en'].lower()}."
        else:
            head_bn = f"এই রবি মৌসুমে {p['short_bn']} চাষ করুন।"
            head_en = f"This Rabi season, grow {p['short_en'].lower()}."
        if risks_bn:
            sub_bn = "আপনার এলাকায় " + ", ".join(risks_bn) + "।"
            sub_en = "In your area: " + ", ".join(risks_en) + "."
        else:
            sub_bn = "আপনার এলাকার আবহাওয়া ও মাটি এখন ভালো অবস্থায় আছে।"
            sub_en = "Weather and soil conditions in your area are favourable."
        return f"{head_bn} {sub_bn}", f"{head_en} {sub_en}"

    # ------------------------------------------------------------ main
    def synthesize(self, location: Dict[str, Any], farmer: Dict[str, Any],
                   reports: Dict[str, Dict[str, Any]], data_source: str) -> Dict[str, Any]:
        zone = zone_key(location["zone_type"])
        # Decide season by season (Rabi is the main decision); later seasons know whether a pulse is already planned.
        ranked: Dict[str, List[Dict[str, Any]]] = {}
        ranked["rabi"] = self._rank("rabi", farmer, reports, zone)
        rabi = ranked["rabi"][0]
        legume = PROFILES[rabi["crop_id"]]["legume"]
        ranked["kharif2"] = self._rank("kharif2", farmer, reports, zone, legume)
        kharif2 = ranked["kharif2"][0]
        legume = legume or PROFILES[kharif2["crop_id"]]["legume"]
        ranked["kharif1"] = self._rank("kharif1", farmer, reports, zone, legume)
        used_days = PROFILES[rabi["crop_id"]]["duration_days"] + PROFILES[kharif2["crop_id"]]["duration_days"]
        kharif1: Optional[Dict[str, Any]] = None
        for cand in ranked["kharif1"]:
            if used_days + PROFILES[cand["crop_id"]]["duration_days"] <= MAX_YEAR_DAYS:
                kharif1 = cand
                break

        sequence = []
        for season, pick in (("rabi", rabi), ("kharif1", kharif1), ("kharif2", kharif2)):
            if pick is None:
                continue
            cid = pick["crop_id"]
            entry = public_profile(cid)
            entry.update({
                "season": season,
                "season_bn": SEASONS[season]["bn"], "season_en": SEASONS[season]["en"],
                "season_months_bn": SEASONS[season]["months_bn"], "season_months_en": SEASONS[season]["months_en"],
                "score": pick["score"],
                "reasons": self._reasons(cid, season, pick, farmer, reports),
                "economics": reports["economics"]["metrics"]["crops"][cid],
                "suitability": reports["agronomy"]["metrics"]["crops"][cid],
            })
            sequence.append(entry)

        alternatives = []
        for alt in ranked["rabi"][1:4]:
            cid = alt["crop_id"]
            if cid == farmer["past_crop"]:
                continue
            prof = public_profile(cid)
            prof["score"] = alt["score"]
            prof["economics"] = reports["economics"]["metrics"]["crops"][cid]
            prof["reasons"] = self._reasons(cid, "rabi", alt, farmer, reports)[:2]
            alternatives.append(prof)

        # ---------------- impact vs. the farmer's current pattern ----------------
        land = farmer["land_area_bigha"]
        econ = reports["economics"]["metrics"]["crops"]
        past_id = farmer["past_crop"] if farmer["past_crop"] in PROFILES else "boro_rice"
        baseline_ids = [past_id] + ([] if PROFILES[past_id]["season"] == "kharif2" else ["aman_rice_short"])
        rec_ids = [s["id"] for s in sequence]
        base_irr = sum(econ[c]["irrigation_cost_per_bigha"] for c in baseline_ids) * land
        rec_irr = sum(econ[c]["irrigation_cost_per_bigha"] for c in rec_ids) * land
        base_profit = sum(econ[c]["profit_per_bigha"] for c in baseline_ids) * land
        rec_profit = sum(econ[c]["profit_per_bigha"] for c in rec_ids) * land
        n_kg_ha = sum(PROFILES[c]["n_fixed"] for c in rec_ids)
        urea_kg_per_bigha = round(n_kg_ha / BIGHA_PER_HECTARE / 0.46, 1)
        rabi_water_saved_pct = None
        if PROFILES[past_id]["season"] == "rabi" and past_id != rabi["crop_id"]:
            pw, rw = PROFILES[past_id]["water_req_mm"], PROFILES[rabi["crop_id"]]["water_req_mm"]
            rabi_water_saved_pct = round((pw - rw) / pw * 100, 1)

        impact = {
            "baseline_crops": baseline_ids,
            "recommended_crops": rec_ids,
            "rabi_water_saved_pct": rabi_water_saved_pct,
            "irrigation_cost_baseline_bdt": round(base_irr),
            "irrigation_cost_recommended_bdt": round(rec_irr),
            "irrigation_cost_saved_bdt": round(base_irr - rec_irr),
            "profit_baseline_bdt": round(base_profit),
            "profit_recommended_bdt": round(rec_profit),
            "profit_change_bdt": round(rec_profit - base_profit),
            "nitrogen_added_kg_per_ha": n_kg_ha,
            "urea_equivalent_kg_per_bigha": urea_kg_per_bigha,
            "land_area_bigha": land,
            "crops_per_year_before": len(baseline_ids),
            "crops_per_year_after": len(rec_ids),
        }

        head_bn, head_en = self._headline(rabi["crop_id"], farmer, reports)
        steps_out = self._now_steps(sequence, reports)
        ml_agents = [r for r in reports.values() if r.get("ml", {}).get("used")]
        if data_source in ("nasa_power_live", "nasa_power_cache"):
            confidence = "high" if len(ml_agents) >= 5 else "medium"
        else:
            confidence = "medium" if len(ml_agents) >= 5 else "low"

        for step in steps_out:
            step["bn"] = bn_digits(step["bn"])
        return {
            "headline_bn": bn_digits(head_bn),
            "headline_en": head_en,
            "priority": farmer["priority"],
            "priority_bn": PRIORITY_BN[farmer["priority"]],
            "priority_en": PRIORITY_EN[farmer["priority"]],
            "main_crop": sequence[0],
            "sequence": sequence,
            "alternatives": alternatives[:3],
            "impact": impact,
            "next_steps": steps_out,
            "confidence": confidence,
            "scoring": {
                "weights": WEIGHTS[farmer["priority"]],
                "ranked": {s: [{"crop_id": r["crop_id"], "score": r["score"], "components": r["components"],
                                "penalties": r["penalties"]} for r in v] for s, v in ranked.items()},
                "kharif1_skipped_for_time": kharif1 is None,
            },
        }
