"""
Rangpur Division location hierarchy: District → Upazila → Union.

The hierarchy JSON is loaded once and never mutated. Every lookup returns a
fresh dict so one request can never leak data into another.

Union display names can be corrected without touching the JSON by placing a
CSV at backend/data/union_names.csv with the columns
``union_id,name_en,name_bn`` (e.g. exported from the BBS union list).
"""

from __future__ import annotations

import copy
import csv
import json
import logging
import math
from functools import lru_cache
from typing import Any, Dict, List, Optional, Tuple

from ..core.config import DATA_DIR
from ..data.bangladesh_regions import DISTRICTS, get_district_profile

log = logging.getLogger("krishi.locations")

HIERARCHY_FILE = DATA_DIR / "rangpur_hierarchy.json"
UNION_NAMES_FILE = DATA_DIR / "union_names.csv"

RANGPUR_DISTRICTS = ["rangpur", "dinajpur", "kurigram", "gaibandha",
                     "nilphamari", "thakurgaon", "panchagarh", "lalmonirhat"]

LAND_TYPES = {
    "high land vita": ("High_Land_Vita", "উঁচু জমি (ভিটা)", "High land"),
    "medium high land": ("Medium_High_Land", "মাঝারি উঁচু জমি", "Medium-high land"),
    "medium low land": ("Medium_Low_Land", "মাঝারি নিচু জমি", "Medium-low land"),
    "char alluvial land": ("Char_Alluvial_Land", "চরের পলি জমি", "Char (river island) land"),
}


class LocationError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _land_type(raw: str) -> Tuple[str, str, str]:
    return LAND_TYPES.get((raw or "").strip().lower().replace("_", " "),
                          ("Medium_High_Land", "মাঝারি উঁচু জমি", "Medium-high land"))


@lru_cache(maxsize=1)
def _load() -> Dict[str, Any]:
    with open(HIERARCHY_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    overrides: Dict[str, Dict[str, str]] = {}
    if UNION_NAMES_FILE.exists():
        with open(UNION_NAMES_FILE, "r", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                uid = (row.get("union_id") or "").strip()
                if uid:
                    overrides[uid] = {k: v.strip() for k, v in row.items() if v and k in ("name_en", "name_bn")}
        log.info("Loaded %d union name overrides", len(overrides))

    union_index: Dict[str, Tuple[str, str]] = {}
    for d_id, d in data["districts"].items():
        for u_key, upz in d["upazilas"].items():
            for un in upz["unions"]:
                un.pop("telemetry", None)  # static placeholder values – real data comes from NASA POWER
                un.update(overrides.get(un["id"], {}))
                union_index[un["id"]] = (d_id, u_key)
    data["_union_index"] = union_index
    return data


def hierarchy_summary() -> Dict[str, Any]:
    """Compact tree for dropdowns (≈ 10x smaller than the raw JSON)."""
    data = _load()
    districts = []
    n_upz = n_union = 0
    for d_id in RANGPUR_DISTRICTS:
        d = data["districts"][d_id]
        prof = DISTRICTS[d_id]
        upazilas = []
        for u_key, upz in sorted(d["upazilas"].items(), key=lambda kv: kv[1]["name_en"]):
            unions = [{
                "id": un["id"], "name_bn": un["name_bn"], "name_en": un["name_en"].replace("_", " "),
                "lat": round(un["lat"], 4), "lon": round(un["lon"], 4),
                "land_type": _land_type(un.get("elevation_type"))[0],
            } for un in upz["unions"]]
            n_union += len(unions)
            upazilas.append({"key": u_key, "name_bn": upz["name_bn"], "name_en": upz["name_en"],
                             "lat": round(upz["lat"], 4), "lon": round(upz["lon"], 4), "unions": unions})
        n_upz += len(upazilas)
        districts.append({
            "id": d_id, "name_bn": prof["name_bn"], "name_en": prof["name_en"],
            "lat": prof["lat"], "lon": prof["lon"], "aez": prof["aez"],
            "primary_risk_bn": prof.get("primary_risk_bn", ""), "primary_risk_en": prof.get("primary_risk", ""),
            "upazilas": upazilas,
        })
    return {"division": "Rangpur", "division_bn": "রংপুর বিভাগ", "total_districts": len(districts),
            "total_upazilas": n_upz, "total_unions": n_union, "districts": districts}


def raw_hierarchy() -> Dict[str, Any]:
    data = copy.deepcopy(_load())
    data.pop("_union_index", None)
    return data


def resolve_location(district_id: str, upazila_key: Optional[str] = None,
                     union_id: Optional[str] = None) -> Dict[str, Any]:
    """Return a fresh, fully-resolved location dict or raise LocationError."""
    d_id = (district_id or "").strip().lower()
    if d_id not in RANGPUR_DISTRICTS:
        raise LocationError("invalid_district",
                            f"District '{district_id}' is not supported. Choose one of: {', '.join(RANGPUR_DISTRICTS)}.")
    data = _load()
    district = get_district_profile(d_id)
    d_tree = data["districts"][d_id]

    upz = None
    union = None
    if union_id:
        uid = union_id.strip().upper()
        owner = data["_union_index"].get(uid)
        if not owner:
            raise LocationError("invalid_union", f"Union '{union_id}' was not found.")
        if owner[0] != d_id:
            raise LocationError("union_district_mismatch",
                                f"Union '{union_id}' belongs to {owner[0]}, not {d_id}.")
        upz = d_tree["upazilas"][owner[1]]
        union = next(u for u in upz["unions"] if u["id"] == uid)
        if upazila_key and upazila_key.strip().lower() != owner[1]:
            raise LocationError("union_upazila_mismatch", f"Union '{union_id}' is not in upazila '{upazila_key}'.")
    elif upazila_key:
        upz = d_tree["upazilas"].get(upazila_key.strip().lower())
        if upz is None:
            raise LocationError("invalid_upazila", f"Upazila '{upazila_key}' was not found in {d_id}.")

    if union:
        lat, lon = union["lat"], union["lon"]
        land_code, land_bn, land_en = _land_type(union.get("elevation_type"))
        elevation = float(union.get("elevation_m") or 30.0)
        basin = union.get("river_basin", "Teesta")
        soil_bn = union.get("soil_texture")
        level = "union"
    else:
        ref = upz or district
        lat, lon = ref["lat"], ref["lon"]
        unions = [u for up in ([upz] if upz else d_tree["upazilas"].values()) for u in up["unions"]]
        # Representative land type: the most common one in the area.
        counts: Dict[str, int] = {}
        for u in unions:
            counts[u.get("elevation_type", "")] = counts.get(u.get("elevation_type", ""), 0) + 1
        dominant = max(counts, key=counts.get) if counts else ""
        land_code, land_bn, land_en = _land_type(dominant)
        elevation = round(sum(float(u.get("elevation_m") or 30) for u in unions) / max(1, len(unions)), 1)
        basin = unions[0].get("river_basin", "Teesta") if unions else "Teesta"
        soil_bn = unions[0].get("soil_texture") if unions else None
        level = "upazila" if upz else "district"

    return {
        "level": level,
        "district_id": d_id,
        "district_name_bn": district["name_bn"],
        "district_name_en": district["name_en"],
        "division_bn": district.get("division_bn", "রংপুর"),
        "aez": district["aez"],
        "zone_type": district["zone_type"],
        "groundwater_stress": district.get("groundwater_stress"),
        "soil_type_en": district.get("soil_type"),
        "primary_risk_bn": district.get("primary_risk_bn"),
        "primary_risk_en": district.get("primary_risk"),
        "upazila_key": (upz or {}).get("key") if upz else None,
        "upazila_name_bn": (upz or {}).get("name_bn"),
        "upazila_name_en": (upz or {}).get("name_en"),
        "union_id": union["id"] if union else None,
        "union_name_bn": union["name_bn"] if union else None,
        "union_name_en": union["name_en"].replace("_", " ") if union else None,
        "lat": round(float(lat), 5),
        "lon": round(float(lon), 5),
        "elevation_m": elevation,
        "land_type": land_code,
        "land_type_bn": land_bn,
        "land_type_en": land_en,
        "river_basin": basin,
        "soil_texture_bn": soil_bn,
    }


def nearest_union(lat: float, lon: float) -> Optional[Dict[str, Any]]:
    """Find the closest union to a GPS position (used by 'use my location')."""
    data = _load()
    best, best_d = None, math.inf
    for d_id in RANGPUR_DISTRICTS:
        for u_key, upz in data["districts"][d_id]["upazilas"].items():
            for un in upz["unions"]:
                dlat = math.radians(un["lat"] - lat)
                dlon = math.radians(un["lon"] - lon)
                a = (math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat)) *
                     math.cos(math.radians(un["lat"])) * math.sin(dlon / 2) ** 2)
                dist = 6371 * 2 * math.asin(math.sqrt(a))
                if dist < best_d:
                    best_d, best = dist, (d_id, u_key, un)
    if not best or best_d > 60:  # outside Rangpur Division
        return None
    d_id, u_key, un = best
    return {"district_id": d_id, "upazila_key": u_key, "union_id": un["id"],
            "union_name_bn": un["name_bn"], "distance_km": round(best_d, 1)}
