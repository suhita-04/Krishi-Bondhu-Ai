"""
NASA POWER climatology client (https://power.larc.nasa.gov).

* Fetches the 2001–2025 monthly climatology (MERRA-2 / GPM / GEOS land
  hydrology) for any coordinate – no API key is required by POWER.
* POWER's native grid is 0.5° × 0.625°, so coordinates are snapped to that
  grid and cached on disk: the 536 unions of Rangpur fall into ~12 cells.
* If the network is unavailable, the closest bundled real NASA response in
  backend/data/raw_nasa/ is used, and the response says so honestly.
"""

from __future__ import annotations

import json
import logging
import math
import threading
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional, Tuple

from ..core.config import DATA_DIR, settings

log = logging.getLogger("krishi.nasa_power")

POWER_URL = "https://power.larc.nasa.gov/api/temporal/climatology/point"
PARAMETERS = ["PRECTOTCORR", "T2M", "T2M_MAX", "TS", "GWETROOT", "GWETTOP",
              "WS2M", "PS", "QV2M", "RH2M", "ALLSKY_SFC_SW_DWN"]
MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
DAYS_IN_MONTH = [31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
RAW_DIR = DATA_DIR / "raw_nasa"

# Long-term Rangpur means used ONLY when a parameter is missing from the
# bundled offline snapshot (it predates WS2M/PS/QV2M). Clearly flagged.
_FALLBACK_MONTHLY = {
    "WS2M": [1.6, 1.9, 2.3, 2.6, 2.4, 2.2, 2.0, 1.9, 1.7, 1.5, 1.4, 1.4],
    "PS": [101.2, 101.0, 100.6, 100.2, 99.9, 99.6, 99.6, 99.7, 100.0, 100.6, 101.0, 101.2],
    "QV2M": [9.5, 10.8, 13.0, 16.6, 19.0, 20.7, 21.0, 20.9, 20.1, 17.0, 12.6, 10.1],
    "RH2M": [80, 70, 60, 66, 76, 84, 86, 86, 86, 82, 78, 80],
    "ALLSKY_SFC_SW_DWN": [3.9, 4.6, 5.4, 5.6, 5.3, 4.6, 4.3, 4.4, 4.1, 4.4, 4.2, 3.8],
}

_lock = threading.Lock()
_memory: Dict[str, Dict[str, Any]] = {}


def snap_to_grid(lat: float, lon: float) -> Tuple[float, float]:
    return round(round(lat / 0.5) * 0.5, 3), round(round(lon / 0.625) * 0.625, 3)


def _cache_file(lat: float, lon: float):
    return settings.nasa_cache_dir / f"power_{lat:.3f}_{lon:.3f}.json"


def _parse(payload: Dict[str, Any]) -> Dict[str, Any]:
    params = payload["properties"]["parameter"]
    fill = payload.get("header", {}).get("fill_value", -999.0)
    monthly: Dict[str, list] = {}
    annual: Dict[str, float] = {}
    for name, values in params.items():
        row = [values.get(m) for m in MONTHS]
        if any(v is None or v == fill for v in row):
            continue
        monthly[name] = [float(v) for v in row]
        if values.get("ANN") not in (None, fill):
            annual[name] = float(values["ANN"])
    return {"monthly": monthly, "annual": annual,
            "range": payload.get("header", {}).get("range", "2001–2025 climatology")}


def _fetch_live(lat: float, lon: float) -> Optional[Dict[str, Any]]:
    query = urllib.parse.urlencode({
        "parameters": ",".join(PARAMETERS), "community": "AG",
        "latitude": lat, "longitude": lon, "format": "JSON",
    })
    req = urllib.request.Request(f"{POWER_URL}?{query}",
                                 headers={"User-Agent": "KrishiBondhuAI/3.0 (NASA Space Apps)"})
    try:
        with urllib.request.urlopen(req, timeout=settings.nasa_timeout_s) as resp:
            if resp.status != 200:
                return None
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:  # network errors, timeouts, bad JSON
        log.warning("NASA POWER request failed for %.3f,%.3f: %s", lat, lon, exc)
        return None


def _nearest_bundled(lat: float, lon: float) -> Tuple[Optional[Dict[str, Any]], float, str]:
    best, best_d, best_name = None, math.inf, ""
    for f in sorted(RAW_DIR.glob("nasa_raw_*.json")):
        try:
            payload = json.loads(f.read_text(encoding="utf-8"))
            p_lon, p_lat = payload["geometry"]["coordinates"][:2]
        except Exception:
            continue
        d = math.hypot((p_lat - lat) * 111.0, (p_lon - lon) * 111.0 * math.cos(math.radians(lat)))
        if d < best_d:
            best, best_d, best_name = payload, d, f.stem.replace("nasa_raw_", "")
    return best, best_d, best_name


def get_climatology(lat: float, lon: float) -> Dict[str, Any]:
    """Return monthly climatology for the POWER grid cell containing (lat, lon)."""
    g_lat, g_lon = snap_to_grid(lat, lon)
    key = f"{g_lat:.3f},{g_lon:.3f}"
    with _lock:
        if key in _memory:
            return json.loads(json.dumps(_memory[key]))  # defensive copy

    result: Optional[Dict[str, Any]] = None
    cache_path = _cache_file(g_lat, g_lon)
    if cache_path.exists():
        try:
            payload = json.loads(cache_path.read_text(encoding="utf-8"))
            result = _parse(payload)
            result["source"] = "nasa_power_cache"
        except Exception as exc:
            log.warning("Ignoring corrupt NASA cache %s: %s", cache_path.name, exc)

    if result is None and settings.nasa_live_fetch:
        payload = _fetch_live(g_lat, g_lon)
        if payload:
            try:
                result = _parse(payload)
                result["source"] = "nasa_power_live"
                settings.nasa_cache_dir.mkdir(parents=True, exist_ok=True)
                cache_path.write_text(json.dumps(payload), encoding="utf-8")
            except Exception as exc:
                log.warning("Unexpected NASA POWER payload: %s", exc)
                result = None

    estimated_params = []
    if result is None:
        payload, dist_km, name = _nearest_bundled(lat, lon)
        if payload is None:
            raise RuntimeError("No NASA POWER data available (offline and no bundled snapshot).")
        result = _parse(payload)
        result["source"] = "nasa_power_bundled"
        result["bundled_reference"] = {"name": name, "distance_km": round(dist_km, 1)}

    for name, values in _FALLBACK_MONTHLY.items():
        if name not in result["monthly"]:
            result["monthly"][name] = list(values)
            estimated_params.append(name)
    if "T2M_MAX" not in result["monthly"] and "T2M" in result["monthly"]:
        result["monthly"]["T2M_MAX"] = [round(t + 5.5, 2) for t in result["monthly"]["T2M"]]
        estimated_params.append("T2M_MAX")

    result["estimated_parameters"] = estimated_params
    result["grid_cell"] = {"lat": g_lat, "lon": g_lon}
    result["annual_rain_mm"] = round(sum(p * d for p, d in zip(result["monthly"]["PRECTOTCORR"], DAYS_IN_MONTH)), 1)

    with _lock:
        _memory[key] = result
    return json.loads(json.dumps(result))


def clear_memory_cache() -> None:
    with _lock:
        _memory.clear()
