"""End-to-end advisory pipeline: location → NASA data → 6 specialists → master plan."""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Any, Dict

from ..agents.agronomy_agent import AgronomyAgent
from ..agents.degradation_agent import DegradationAgent
from ..agents.drought_agent import DroughtAgent
from ..agents.economic_agent import EconomicAgent
from ..agents.flood_agent import FloodAgent
from ..agents.master_agent import MasterRotationAgent
from ..agents.soil_agent import SoilAgent
from ..data.bangladesh_regions import get_district_profile
from ..services import nasa_power
from ..services.locations import resolve_location
from .features import build_features

log = logging.getLogger("krishi.pipeline")

_SOURCE_TEXT = {
    "nasa_power_live": ("নাসা POWER থেকে সরাসরি আনা তথ্য", "Fetched live from NASA POWER"),
    "nasa_power_cache": ("নাসা POWER তথ্য (সংরক্ষিত কপি)", "NASA POWER data (cached copy)"),
    "nasa_power_bundled": ("নাসা POWER তথ্য (নিকটতম সংরক্ষিত পয়েন্ট – অফলাইন)",
                           "NASA POWER data from the nearest bundled point (offline)"),
}


class AdvisoryPipeline:
    def __init__(self) -> None:
        self.flood = FloodAgent()
        self.drought = DroughtAgent()
        self.soil = SoilAgent()
        self.agronomy = AgronomyAgent()
        self.economics = EconomicAgent()
        self.fatigue = DegradationAgent()
        self.master = MasterRotationAgent()

    def models_loaded(self) -> Dict[str, bool]:
        return {a.agent_id: a.model is not None for a in
                (self.flood, self.drought, self.soil, self.agronomy, self.economics, self.fatigue)}

    def run(self, farmer: Dict[str, Any]) -> Dict[str, Any]:
        started = time.perf_counter()
        location = resolve_location(farmer["region_id"], farmer.get("upazila"), farmer.get("union_id"))
        district = get_district_profile(location["district_id"])
        climate = nasa_power.get_climatology(location["lat"], location["lon"])
        features = build_features(location, climate, district)

        ctx = {"location": location, "climate": climate, "features": features, "farmer": farmer}
        reports = {
            "flood": self.flood.evaluate(ctx),
            "drought": self.drought.evaluate(ctx),
            "soil": self.soil.evaluate(ctx),
            "soil_fatigue": self.fatigue.evaluate(ctx),
            "agronomy": self.agronomy.evaluate(ctx),
            "economics": self.economics.evaluate(ctx),
        }
        plan = self.master.synthesize(location, farmer, reports, climate["source"])

        src_bn, src_en = _SOURCE_TEXT[climate["source"]]
        lineage = {
            "source": climate["source"],
            "source_bn": src_bn,
            "source_en": src_en,
            "provider": "NASA POWER (power.larc.nasa.gov) – MERRA-2, GPM IMERG-corrected precipitation, GEOS land hydrology",
            "climatology_period": climate.get("range"),
            "grid_cell": climate["grid_cell"],
            "bundled_reference": climate.get("bundled_reference"),
            "estimated_parameters": climate["estimated_parameters"],
            "location_level": location["level"],
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "processing_ms": round((time.perf_counter() - started) * 1000),
        }
        return {
            "success": True,
            "query": farmer,
            "location": location,
            "plan": plan,
            "agents": reports,
            "climate": {"summary": features["summary"], "monthly": features["monthly"]},
            "data_lineage": lineage,
        }


_pipeline: AdvisoryPipeline | None = None


def get_pipeline() -> AdvisoryPipeline:
    global _pipeline
    if _pipeline is None:
        _pipeline = AdvisoryPipeline()
    return _pipeline
