"""Decision-engine regression tests – each one guards a bug found in the audit."""

import copy

import pytest

from backend.data.bangladesh_regions import DISTRICTS
from backend.services.locations import hierarchy_summary

RANGPUR = ["rangpur", "dinajpur", "kurigram", "gaibandha", "nilphamari", "thakurgaon", "panchagarh", "lalmonirhat"]


def analyze(client, **kw):
    body = {"region_id": "rangpur", **kw}
    return client.post("/api/analyze", json=body)


def first_union(district_id, land_type=None):
    h = hierarchy_summary()
    d = next(x for x in h["districts"] if x["id"] == district_id)
    for u in d["upazilas"]:
        for un in u["unions"]:
            if land_type is None or un["land_type"] == land_type:
                return u["key"], un["id"]
    pytest.skip(f"no union with land type {land_type} in {district_id}")


def test_health_reports_all_models_loaded(client):
    r = client.get("/api/health").json()
    assert r["status"] == "ok"
    assert all(r["models_loaded"].values())


def test_union_selection_does_not_leak_between_requests(client):
    """Bug: main.py mutated the global DISTRICTS dict, so one farmer's union leaked into the next answer."""
    before = copy.deepcopy(DISTRICTS["rangpur"])
    upz, uid = first_union("rangpur")
    r1 = analyze(client, upazila=upz, union_id=uid).json()
    assert r1["location"]["union_id"] == uid
    r2 = analyze(client).json()
    assert r2["location"]["union_id"] is None
    assert DISTRICTS["rangpur"] == before


def test_master_uses_farmer_inputs(client):
    """Bug: past crop / monoculture years / land size did not change the master plan."""
    base = analyze(client, past_crop="boro_rice", monoculture_years=1, land_area_bigha=2).json()["plan"]
    more_land = analyze(client, past_crop="boro_rice", monoculture_years=1, land_area_bigha=10).json()["plan"]
    assert more_land["impact"]["profit_recommended_bdt"] == pytest.approx(base["impact"]["profit_recommended_bdt"] * 5, rel=0.01)

    fatigued = analyze(client, past_crop="boro_rice", monoculture_years=6).json()
    assert fatigued["agents"]["soil_fatigue"]["level"] == "high"


def test_master_never_recommends_repeating_long_monoculture(client):
    for crop in ["potato", "maize", "wheat", "mustard", "lentil"]:
        plan = analyze(client, past_crop=crop, monoculture_years=5).json()["plan"]
        assert plan["main_crop"]["id"] != crop, crop


def test_priority_changes_the_plan(client):
    plans = {p: tuple(s["id"] for s in analyze(client, priority=p).json()["plan"]["sequence"])
             for p in ("water_saving", "soil_health", "max_profit")}
    assert len(set(plans.values())) >= 2


def test_piedmont_districts_use_piedmont_zone(client):
    """Bug: Dinajpur/Thakurgaon/Panchagarh were SANDY_DROUGHT so the piedmont branch never ran."""
    for d in ("dinajpur", "thakurgaon", "panchagarh"):
        assert "PIEDMONT" in DISTRICTS[d]["zone_type"]
        r = analyze(client, region_id=d).json()
        assert r["agents"]["agronomy"]["metrics"]["zone"] == "piedmont"


def test_headline_matches_agent_findings(client):
    """Bug: the master always said 'high drought risk' regardless of the drought agent."""
    r = analyze(client).json()
    head = r["plan"]["headline_en"].lower()
    drought = r["agents"]["drought"]
    if drought["level"] == "low":
        assert "drought" not in head
    else:
        assert drought["title_en"].lower() in head


def test_char_lowland_gets_flood_aware_plan(client):
    upz, uid = first_union("gaibandha", "Char_Alluvial_Land")
    r = analyze(client, region_id="gaibandha", upazila=upz, union_id=uid, priority="water_saving").json()
    assert r["agents"]["flood"]["level"] in ("moderate", "high")
    if r["agents"]["flood"]["level"] == "high":
        assert r["plan"]["sequence"][-1]["id"] == "aman_rice_submergence"


def test_soil_agent_uses_model_labels(client):
    """Bug: soil agent compared against labels the model never outputs."""
    r = analyze(client).json()["agents"]["soil"]
    assert r["ml"]["used"] is True
    assert r["ml"]["prediction"] in {"Critical_Deficit", "Moderate_Stress", "Optimal", "Waterlogged_Saturation"}


def test_every_rangpur_district_and_goal_works(client):
    for d in RANGPUR:
        for p in ("water_saving", "soil_health", "max_profit"):
            r = analyze(client, region_id=d, priority=p)
            assert r.status_code == 200, (d, p, r.text)
            plan = r.json()["plan"]
            assert 2 <= len(plan["sequence"]) <= 3
            assert sum(s["duration_days"] for s in plan["sequence"]) <= 335


def test_data_lineage_is_honest_offline(client):
    lin = analyze(client).json()["data_lineage"]
    assert lin["source"] == "nasa_power_bundled"
    assert "WS2M" in lin["estimated_parameters"]


@pytest.mark.parametrize("body,code", [
    ({"priority": "xyz"}, 422),
    ({"monoculture_years": -5}, 422),
    ({"land_area_bigha": 0}, 422),
    ({"land_area_bigha": -3}, 422),
    ({"past_crop": "banana"}, 422),
    ({"region_id": "dhaka"}, 422),
    ({"union_id": "NOPE"}, 400),
    ({"unexpected": 1}, 422),
])
def test_invalid_input_is_rejected(client, body, code):
    r = analyze(client, **body)
    assert r.status_code == code, r.text
    assert "message_bn" in r.json()["detail"]


def test_union_from_other_district_is_rejected(client):
    _, uid = first_union("kurigram")
    r = analyze(client, region_id="rangpur", union_id=uid)
    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "union_district_mismatch"


def test_district_id_is_trimmed_and_case_insensitive(client):
    assert analyze(client, region_id="  Rangpur ").status_code == 200


def test_reference_endpoints(client):
    h = client.get("/api/hierarchy").json()
    assert h["total_districts"] == 8 and h["total_unions"] == 536 and h["total_upazilas"] == 58
    crops = client.get("/api/crops").json()
    assert {"rabi", "kharif1", "kharif2"} <= set(crops["seasons"])
    assert client.get("/api/districts").json()["total"] == 8
    meta = client.get("/api/models-metadata").json()
    assert "label_provenance" in meta


def test_locate_nearest_union(client):
    ok = client.get("/api/locate", params={"lat": 25.74, "lon": 89.27})
    assert ok.status_code == 200 and ok.json()["district_id"] == "rangpur"
    far = client.get("/api/locate", params={"lat": 23.8, "lon": 90.4})  # Dhaka
    assert far.status_code == 404


def test_imagery_disabled_without_key(client):
    r = client.get("/api/nasa/imagery", params={"lat": 25.7, "lon": 89.2})
    assert r.status_code == 503
