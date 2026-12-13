"""NASA POWER client: grid snapping, live fetch + disk cache, offline fallback."""

import json

from backend.services import nasa_power

FAKE = {
    "geometry": {"coordinates": [89.375, 25.5, 30]},
    "header": {"fill_value": -999.0, "range": "test"},
    "properties": {"parameter": {
        name: {**{m: v for m, v in zip(nasa_power.MONTHS, [base + i * 0.1 for i in range(12)])}, "ANN": base}
        for name, base in {"PRECTOTCORR": 5.0, "T2M": 25.0, "T2M_MAX": 31.0, "TS": 25.5, "GWETROOT": 0.6,
                           "GWETTOP": 0.55, "WS2M": 2.0, "PS": 100.2, "QV2M": 15.0, "RH2M": 78.0,
                           "ALLSKY_SFC_SW_DWN": 4.5}.items()}},
}


def test_snap_to_grid():
    assert nasa_power.snap_to_grid(25.74, 89.27) == (25.5, 89.375)


def test_live_fetch_is_cached(monkeypatch, tmp_path):
    from backend.core import config
    monkeypatch.setattr(config.settings, "nasa_cache_dir", tmp_path, raising=False)
    monkeypatch.setattr(config.settings, "nasa_live_fetch", True, raising=False)
    nasa_power.clear_memory_cache()
    calls = []
    monkeypatch.setattr(nasa_power, "_fetch_live", lambda lat, lon: calls.append((lat, lon)) or json.loads(json.dumps(FAKE)))

    first = nasa_power.get_climatology(25.74, 89.27)
    assert first["source"] == "nasa_power_live" and first["estimated_parameters"] == []
    assert len(list(tmp_path.glob("power_*.json"))) == 1

    nasa_power.clear_memory_cache()
    second = nasa_power.get_climatology(25.70, 89.30)  # same grid cell
    assert second["source"] == "nasa_power_cache"
    assert len(calls) == 1
    nasa_power.clear_memory_cache()


def test_offline_fallback_is_labelled(monkeypatch, tmp_path):
    from backend.core import config
    monkeypatch.setattr(config.settings, "nasa_cache_dir", tmp_path, raising=False)
    monkeypatch.setattr(config.settings, "nasa_live_fetch", True, raising=False)
    nasa_power.clear_memory_cache()
    monkeypatch.setattr(nasa_power, "_fetch_live", lambda lat, lon: None)
    data = nasa_power.get_climatology(26.0, 88.5)
    assert data["source"] == "nasa_power_bundled"
    assert data["bundled_reference"]["name"] == "rangpur"
    assert "WS2M" in data["estimated_parameters"]
    nasa_power.clear_memory_cache()
