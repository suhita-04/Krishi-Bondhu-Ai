"""
Shared contract for all specialist agents.

Every agent returns the same report shape so the Master Agent can reason over
them uniformly:

    severity      0 = low / good, 1 = moderate, 2 = high / bad
    level         "low" | "moderate" | "high"
    ml            what the trained model said (or why it was not used)
    metrics       the numbers the decision was based on
    title/message/advice in Bangla (bn) and English (en)
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
import pandas as pd

from ..core.config import MODELS_DIR

log = logging.getLogger("krishi.agents")

LEVELS = ["low", "moderate", "high"]
LEVEL_BN = {"low": "কম", "moderate": "মাঝারি", "high": "বেশি"}
MONTH_BN = ["জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল", "মে", "জুন", "জুলাই",
            "আগস্ট", "সেপ্টেম্বর", "অক্টোবর", "নভেম্বর", "ডিসেম্বর"]
MONTH_EN = ["January", "February", "March", "April", "May", "June", "July",
            "August", "September", "October", "November", "December"]

_MODEL_CACHE: Dict[str, Any] = {}
_BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def bn_digits(text: str) -> str:
    """Show numbers in Bangla digits inside Bangla sentences."""
    return str(text).translate(_BN_DIGITS)


def load_model(filename: str):
    """Load a joblib model once per process; return None if unavailable."""
    if filename in _MODEL_CACHE:
        return _MODEL_CACHE[filename]
    path: Path = MODELS_DIR / filename
    model = None
    if path.exists():
        try:
            model = joblib.load(path)
        except Exception as exc:
            log.error("Failed to load model %s: %s", filename, exc)
    else:
        log.error("Model file missing: %s", path)
    _MODEL_CACHE[filename] = model
    return model


class BaseAgent(ABC):
    agent_id: str = "base"
    name_bn: str = ""
    name_en: str = ""
    icon: str = "📡"
    model_file: Optional[str] = None
    data_sources: List[str] = []

    def __init__(self) -> None:
        self.model = load_model(self.model_file) if self.model_file else None

    # ------------------------------------------------------------------ ML
    def predict(self, rows: List[Dict[str, float]]) -> Optional[List[Dict[str, Any]]]:
        """Batch prediction → [{label, confidence}] or None if the model is unavailable."""
        if self.model is None or not rows:
            return None
        try:
            frame = pd.DataFrame(rows, columns=list(self.model.feature_names_in_))
            labels = self.model.predict(frame)
            probs = self.model.predict_proba(frame)
            return [{"label": str(lab), "confidence_pct": round(float(np.max(p)) * 100, 1)}
                    for lab, p in zip(labels, probs)]
        except Exception as exc:
            log.warning("%s prediction failed: %s", self.agent_id, exc)
            return None

    # ------------------------------------------------------------- helpers
    def report(self, *, severity: int, season: str, title_bn: str, title_en: str,
               message_bn: str, message_en: str, advice_bn: str, advice_en: str,
               metrics: Dict[str, Any], ml: Dict[str, Any], kind: Optional[str] = None) -> Dict[str, Any]:
        severity = int(max(0, min(2, severity)))
        return {
            "agent_id": self.agent_id,
            "name_bn": self.name_bn,
            "name_en": self.name_en,
            "icon": self.icon,
            "season": season,
            "severity": severity,
            "level": LEVELS[severity],
            "level_bn": LEVEL_BN[LEVELS[severity]],
            "kind": kind,
            "title_bn": bn_digits(title_bn),
            "title_en": title_en,
            "message_bn": bn_digits(message_bn),
            "message_en": message_en,
            "advice_bn": bn_digits(advice_bn),
            "advice_en": advice_en,
            "metrics": metrics,
            "ml": ml,
            "data_sources": self.data_sources,
        }

    @staticmethod
    def ml_block(model_name: str, result: Optional[Dict[str, Any]], severity_from_ml: Optional[int],
                 note_en: str = "") -> Dict[str, Any]:
        if result is None:
            return {"model": model_name, "used": False, "prediction": None, "confidence_pct": None,
                    "note_en": "Model unavailable – rule-based estimate used."}
        return {"model": model_name, "used": True, "prediction": result["label"],
                "confidence_pct": result["confidence_pct"], "severity": severity_from_ml, "note_en": note_en}

    @abstractmethod
    def evaluate(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        """ctx = {'location', 'climate', 'features', 'farmer'}"""
