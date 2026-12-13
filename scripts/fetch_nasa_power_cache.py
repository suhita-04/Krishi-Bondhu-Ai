"""
Pre-download NASA POWER climatology for every grid cell that covers a union
of Rangpur Division, so the deployed app works even if NASA is unreachable.

Run once from the project root (needs internet, no API key):

    python scripts/fetch_nasa_power_cache.py

Files are written to backend/data/nasa_power_cache/ (public NASA data – safe to commit).
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.services import nasa_power  # noqa: E402
from backend.services.locations import hierarchy_summary  # noqa: E402


def main() -> int:
    cells = {}
    for d in hierarchy_summary()["districts"]:
        for u in d["upazilas"]:
            for un in u["unions"]:
                cells.setdefault(nasa_power.snap_to_grid(un["lat"], un["lon"]), (un["lat"], un["lon"]))
    print(f"{len(cells)} NASA POWER grid cells cover the 536 unions.")
    failed = 0
    for i, ((g_lat, g_lon), (lat, lon)) in enumerate(sorted(cells.items()), 1):
        nasa_power.clear_memory_cache()
        data = nasa_power.get_climatology(lat, lon)
        ok = data["source"] in ("nasa_power_live", "nasa_power_cache")
        failed += not ok
        print(f"[{i}/{len(cells)}] {g_lat:.3f}N {g_lon:.3f}E → {data['source']}"
              f"  annual rain {data['annual_rain_mm']:.0f} mm")
        if data["source"] == "nasa_power_live":
            time.sleep(1.0)  # be polite to NASA's servers
    print("Done." if not failed else f"{failed} cell(s) could not be downloaded – check your internet connection.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
