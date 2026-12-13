"""
Farmer-facing crop profiles for the Rangpur Division advisor.

Extends the base crop table (crop_database.CROPS) with the agronomic facts the
decision engine needs: short local names, season windows, legume nitrogen
fixation, sensitivity to waterlogging / lodging and a zone suitability score
for the three agro-ecological settings of Rangpur Division.

Values are typical figures from BARI/BRRI/DAE extension material and are meant
as planning guidance, not field-trial results.
"""

from __future__ import annotations

import copy
from typing import Any, Dict, List

from .crop_database import CROPS

# Zone keys used by the advisor (derived from district zone_type).
ZONE_TISTA = "tista"        # Tista Meander Floodplain – Rangpur, Nilphamari
ZONE_PIEDMONT = "piedmont"  # Old Himalayan Piedmont – Dinajpur, Thakurgaon, Panchagarh
ZONE_CHAR = "char"          # Active Tista/Brahmaputra chars – Kurigram, Gaibandha, Lalmonirhat


def zone_key(zone_type: str) -> str:
    z = (zone_type or "").upper()
    if "CHAR" in z:
        return ZONE_CHAR
    if "PIEDMONT" in z:
        return ZONE_PIEDMONT
    return ZONE_TISTA


SEASONS = {
    "kharif1": {"bn": "খরিফ-১", "en": "Kharif-1", "months_bn": "মার্চ – জুন", "months_en": "Mar – Jun"},
    "kharif2": {"bn": "খরিফ-২ (আমন)", "en": "Kharif-2 (Aman)", "months_bn": "জুলাই – অক্টোবর", "months_en": "Jul – Oct"},
    "rabi": {"bn": "রবি (শীত)", "en": "Rabi (Winter)", "months_bn": "নভেম্বর – ফেব্রুয়ারি", "months_en": "Nov – Feb"},
}

# Crops the Random-Forest crop-risk model was actually trained on.
ML_TRAINED_CROPS = {"mustard", "lentil", "boro_rice", "aman_rice_short", "mungbean",
                    "wheat", "maize", "potato", "jute"}

_EXTRA: Dict[str, Dict[str, Any]] = {
    # ------------------------------ Rabi ------------------------------
    "mustard": dict(season="rabi", short_bn="সরিষা", short_en="Mustard", icon="🌼", family="brassica",
                    n_fixed=0, waterlog_sensitivity=0.9, lodging_sensitivity=0.3,
                    sow_bn="অক্টোবরের শেষ – নভেম্বর", sow_en="Late Oct – Nov",
                    harvest_bn="জানুয়ারি – ফেব্রুয়ারি", harvest_en="Jan – Feb",
                    suit={ZONE_TISTA: 0.9, ZONE_PIEDMONT: 0.9, ZONE_CHAR: 0.8}),
    "lentil": dict(season="rabi", short_bn="মসুর ডাল", short_en="Lentil", icon="🫘", family="legume",
                   n_fixed=60, waterlog_sensitivity=0.95, lodging_sensitivity=0.1,
                   sow_bn="অক্টোবরের শেষ – নভেম্বর", sow_en="Late Oct – Nov",
                   harvest_bn="ফেব্রুয়ারি – মার্চ", harvest_en="Feb – Mar",
                   suit={ZONE_TISTA: 0.7, ZONE_PIEDMONT: 0.6, ZONE_CHAR: 0.75}),
    "wheat": dict(season="rabi", short_bn="গম", short_en="Wheat", icon="🌾", family="cereal",
                  n_fixed=0, waterlog_sensitivity=0.7, lodging_sensitivity=0.6,
                  sow_bn="১৫ – ৩০ নভেম্বর", sow_en="15 – 30 Nov",
                  harvest_bn="মার্চ", harvest_en="March",
                  suit={ZONE_TISTA: 0.7, ZONE_PIEDMONT: 0.95, ZONE_CHAR: 0.5}),
    "maize": dict(season="rabi", short_bn="ভুট্টা", short_en="Maize", icon="🌽", family="cereal",
                  n_fixed=0, waterlog_sensitivity=0.7, lodging_sensitivity=0.8,
                  sow_bn="নভেম্বর – ডিসেম্বর", sow_en="Nov – Dec",
                  harvest_bn="এপ্রিল – মে", harvest_en="Apr – May",
                  suit={ZONE_TISTA: 0.9, ZONE_PIEDMONT: 0.85, ZONE_CHAR: 0.9}),
    "potato": dict(season="rabi", short_bn="আলু", short_en="Potato", icon="🥔", family="solanaceae",
                   n_fixed=0, waterlog_sensitivity=0.9, lodging_sensitivity=0.0,
                   sow_bn="নভেম্বর", sow_en="November",
                   harvest_bn="ফেব্রুয়ারি – মার্চ", harvest_en="Feb – Mar",
                   suit={ZONE_TISTA: 0.95, ZONE_PIEDMONT: 0.85, ZONE_CHAR: 0.5}),
    "groundnut": dict(season="rabi", short_bn="চিনাবাদাম", short_en="Groundnut", icon="🥜", family="legume",
                      n_fixed=80, waterlog_sensitivity=0.8, lodging_sensitivity=0.0,
                      sow_bn="নভেম্বর – জানুয়ারি", sow_en="Nov – Jan",
                      harvest_bn="এপ্রিল – মে", harvest_en="Apr – May",
                      suit={ZONE_TISTA: 0.5, ZONE_PIEDMONT: 0.4, ZONE_CHAR: 0.9}),
    "sunflower": dict(season="rabi", short_bn="সূর্যমুখী", short_en="Sunflower", icon="🌻", family="aster",
                      n_fixed=0, waterlog_sensitivity=0.7, lodging_sensitivity=0.7,
                      sow_bn="নভেম্বর – ডিসেম্বর", sow_en="Nov – Dec",
                      harvest_bn="মার্চ", harvest_en="March",
                      suit={ZONE_TISTA: 0.4, ZONE_PIEDMONT: 0.4, ZONE_CHAR: 0.5}),
    "boro_rice": dict(season="rabi", short_bn="বোরো ধান", short_en="Boro rice", icon="🌾", family="rice",
                      n_fixed=0, waterlog_sensitivity=0.0, lodging_sensitivity=0.5,
                      sow_bn="জানুয়ারি – ফেব্রুয়ারি (রোপণ)", sow_en="Jan – Feb (transplant)",
                      harvest_bn="এপ্রিল – মে", harvest_en="Apr – May",
                      suit={ZONE_TISTA: 0.7, ZONE_PIEDMONT: 0.7, ZONE_CHAR: 0.6}),
    # ---------------------------- Kharif-1 ----------------------------
    "mungbean": dict(season="kharif1", short_bn="মুগ ডাল", short_en="Mungbean", icon="🫛", family="legume",
                     n_fixed=40, waterlog_sensitivity=0.8, lodging_sensitivity=0.1,
                     sow_bn="মার্চ – এপ্রিল", sow_en="Mar – Apr",
                     harvest_bn="মে – জুন", harvest_en="May – Jun",
                     suit={ZONE_TISTA: 0.8, ZONE_PIEDMONT: 0.8, ZONE_CHAR: 0.8}),
    "jute": dict(season="kharif1", short_bn="পাট", short_en="Jute", icon="🌿", family="fibre",
                 n_fixed=0, waterlog_sensitivity=0.1, lodging_sensitivity=0.3,
                 sow_bn="মার্চ – এপ্রিল", sow_en="Mar – Apr",
                 harvest_bn="জুলাই – আগস্ট", harvest_en="Jul – Aug",
                 suit={ZONE_TISTA: 0.7, ZONE_PIEDMONT: 0.5, ZONE_CHAR: 0.8}),
    "aush_rice": dict(season="kharif1", short_bn="আউশ ধান", short_en="Aus rice", icon="🌾", family="rice",
                      n_fixed=0, waterlog_sensitivity=0.1, lodging_sensitivity=0.4,
                      sow_bn="এপ্রিল – মে", sow_en="Apr – May",
                      harvest_bn="জুলাই – আগস্ট", harvest_en="Jul – Aug",
                      suit={ZONE_TISTA: 0.6, ZONE_PIEDMONT: 0.6, ZONE_CHAR: 0.5}),
    # ---------------------------- Kharif-2 ----------------------------
    "aman_rice_short": dict(season="kharif2", short_bn="আমন ধান (স্বল্পমেয়াদী)", short_en="Short-duration Aman",
                            icon="🌾", family="rice", n_fixed=0, waterlog_sensitivity=0.3, lodging_sensitivity=0.4,
                            sow_bn="জুলাই (রোপণ)", sow_en="July (transplant)",
                            harvest_bn="অক্টোবর", harvest_en="October",
                            suit={ZONE_TISTA: 0.95, ZONE_PIEDMONT: 0.95, ZONE_CHAR: 0.7}),
    "aman_rice_submergence": dict(season="kharif2", short_bn="বন্যা-সহনশীল আমন (ব্রি ধান ৫১/৫২)",
                                  short_en="Flood-tolerant Aman (BRRI 51/52)", icon="🌾", family="rice",
                                  n_fixed=0, waterlog_sensitivity=0.0, lodging_sensitivity=0.3,
                                  sow_bn="জুলাই – আগস্ট (রোপণ)", sow_en="Jul – Aug (transplant)",
                                  harvest_bn="নভেম্বর", harvest_en="November",
                                  suit={ZONE_TISTA: 0.55, ZONE_PIEDMONT: 0.4, ZONE_CHAR: 0.9}),
    "blackgram": dict(season="kharif2", short_bn="মাসকলাই", short_en="Blackgram", icon="🫘", family="legume",
                      n_fixed=40, waterlog_sensitivity=0.8, lodging_sensitivity=0.1,
                      sow_bn="আগস্ট – সেপ্টেম্বর", sow_en="Aug – Sep",
                      harvest_bn="অক্টোবর – নভেম্বর", harvest_en="Oct – Nov",
                      suit={ZONE_TISTA: 0.5, ZONE_PIEDMONT: 0.5, ZONE_CHAR: 0.8}),
}

# Bangladesh unit conversions used across the advisor.
KG_PER_MAUND = 40.0
BIGHA_PER_HECTARE = 7.47  # 1 bigha = 33 decimal ≈ 0.1338 ha


def _build() -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for crop_id, extra in _EXTRA.items():
        base = copy.deepcopy(CROPS[crop_id])
        base.update(copy.deepcopy(extra))
        base["legume"] = base["family"] == "legume"
        base["ml_trained"] = crop_id in ML_TRAINED_CROPS
        base["cost_per_bigha_bdt"] = base["input_cost_per_bigha_bdt"] + base["irrigation_cost_bdt"]
        base["revenue_per_bigha_bdt"] = round(base["expected_yield_mound_per_bigha"] * base["market_price_per_mound_bdt"])
        base["profit_per_bigha_bdt"] = base["revenue_per_bigha_bdt"] - base["cost_per_bigha_bdt"]
        out[crop_id] = base
    return out


PROFILES: Dict[str, Dict[str, Any]] = _build()


def candidates_for(season: str) -> List[str]:
    return [cid for cid, p in PROFILES.items() if p["season"] == season]


def public_profile(crop_id: str) -> Dict[str, Any]:
    p = PROFILES[crop_id]
    keys = ["id", "name_bn", "name_en", "short_bn", "short_en", "icon", "season", "duration_days",
            "water_req_mm", "root_depth_cm", "legume", "n_fixed", "sow_bn", "sow_en", "harvest_bn",
            "harvest_en", "cost_per_bigha_bdt", "revenue_per_bigha_bdt", "profit_per_bigha_bdt",
            "irrigation_cost_bdt", "expected_yield_mound_per_bigha", "market_price_per_mound_bdt",
            "drought_tolerance", "flood_tolerance", "ml_trained", "notes"]
    return {k: p.get(k) for k in keys}


# Crops a farmer can pick as "what did you grow before?"
PAST_CROP_CHOICES = ["boro_rice", "potato", "maize", "wheat", "mustard", "lentil",
                     "aman_rice_short", "jute", "groundnut", "mungbean", "aush_rice"]
