"""
Server-side proxy for NASA's Earth imagery API (api.nasa.gov, Landsat).

The NASA API key lives only in the server environment (NASA_API_KEY). The
browser calls /api/nasa/imagery and never sees the key. Requests are limited
to Rangpur Division, snapped to a ~1 km grid and cached on disk so the key's
hourly quota is not exhausted.
"""

from __future__ import annotations

import hashlib
import logging
import urllib.parse
import urllib.request
from typing import Optional

from ..core.config import DATA_DIR, settings

log = logging.getLogger("krishi.nasa_imagery")

EARTH_IMAGERY_URL = "https://api.nasa.gov/planetary/earth/imagery"
CACHE_DIR = DATA_DIR / "nasa_imagery_cache"
RANGPUR_BOUNDS = (24.9, 26.8, 87.9, 90.1)  # lat_min, lat_max, lon_min, lon_max


def is_enabled() -> bool:
    return bool(settings.nasa_api_key)


def in_service_area(lat: float, lon: float) -> bool:
    lat_min, lat_max, lon_min, lon_max = RANGPUR_BOUNDS
    return lat_min <= lat <= lat_max and lon_min <= lon <= lon_max


def fetch_imagery(lat: float, lon: float, dim: float = 0.06) -> Optional[bytes]:
    """Return PNG bytes of a Landsat scene around the point, or None."""
    if not is_enabled():
        return None
    lat, lon = round(lat, 2), round(lon, 2)  # ~1 km snapping → better cache hits
    cache_key = hashlib.sha1(f"{lat},{lon},{dim}".encode()).hexdigest()[:16]
    cache_file = CACHE_DIR / f"{cache_key}.png"
    if cache_file.exists() and cache_file.stat().st_size > 1000:
        return cache_file.read_bytes()

    query = urllib.parse.urlencode({"lat": lat, "lon": lon, "dim": dim, "api_key": settings.nasa_api_key})
    req = urllib.request.Request(f"{EARTH_IMAGERY_URL}?{query}",
                                 headers={"User-Agent": "KrishiBondhuAI/3.0"})
    try:
        with urllib.request.urlopen(req, timeout=settings.nasa_timeout_s + 8) as resp:
            ctype = resp.headers.get("Content-Type", "")
            data = resp.read()
            if resp.status != 200 or "image" not in ctype or len(data) < 1000:
                return None
    except Exception as exc:
        # Never log the URL: it contains the API key.
        log.warning("NASA Earth imagery unavailable for %.2f,%.2f (%s)", lat, lon, type(exc).__name__)
        return None

    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cache_file.write_bytes(data)
    except OSError:
        pass
    return data
