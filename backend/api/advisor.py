"""Advisory endpoints: run analysis, saved farms and history."""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Query, status
from starlette.concurrency import run_in_threadpool

from ..core.database import get_conn, transaction
from ..engine.pipeline import get_pipeline
from ..services.locations import LocationError
from .deps import api_error, current_user, optional_user
from .schemas import AnalysisRequest, FarmIn

router = APIRouter(prefix="/api", tags=["advisor"])

_LOCATION_MSG_BN = {
    "invalid_district": "এই জেলাটি এখনো সমর্থিত নয়।",
    "invalid_upazila": "উপজেলাটি পাওয়া যায়নি।",
    "invalid_union": "ইউনিয়নটি পাওয়া যায়নি।",
    "union_district_mismatch": "ইউনিয়নটি নির্বাচিত জেলার মধ্যে নয়।",
    "union_upazila_mismatch": "ইউনিয়নটি নির্বাচিত উপজেলার মধ্যে নয়।",
}


def _summary(result: Dict[str, Any]) -> Dict[str, Any]:
    plan = result["plan"]
    loc = result["location"]
    return {
        "headline_bn": plan["headline_bn"], "headline_en": plan["headline_en"],
        "sequence": [{"id": s["id"], "short_bn": s["short_bn"], "short_en": s["short_en"], "icon": s["icon"],
                      "season": s["season"]} for s in plan["sequence"]],
        "impact": plan["impact"],
        "location": {k: loc[k] for k in ("district_id", "district_name_bn", "district_name_en", "upazila_name_bn",
                                          "upazila_name_en", "union_id", "union_name_bn", "union_name_en")},
        "risks": {k: {"level": v["level"], "title_bn": v["title_bn"], "title_en": v["title_en"]}
                  for k, v in result["agents"].items() if k in ("flood", "drought", "soil", "soil_fatigue")},
    }


@router.post("/analyze")
async def analyze(body: AnalysisRequest, user: Optional[Dict[str, Any]] = Depends(optional_user)):
    farmer = body.model_dump(exclude={"union_name", "save", "farm_id"})
    if body.farm_id is not None:
        if user is None:
            raise api_error(status.HTTP_401_UNAUTHORIZED, "not_authenticated",
                            "অনুগ্রহ করে আগে লগইন করুন।", "Please sign in first.")
        with get_conn() as conn:
            owns = conn.execute("SELECT 1 FROM farms WHERE id = ? AND user_id = ?",
                                (body.farm_id, user["id"])).fetchone()
        if not owns:
            raise api_error(status.HTTP_404_NOT_FOUND, "farm_not_found", "জমিটি পাওয়া যায়নি।", "Farm not found.")
    try:
        # CPU-bound model inference + possible network call → keep the event loop free.
        result = await run_in_threadpool(get_pipeline().run, farmer)
    except LocationError as exc:
        raise api_error(status.HTTP_400_BAD_REQUEST, exc.code, _LOCATION_MSG_BN.get(exc.code, "অবস্থান সঠিক নয়।"), str(exc))

    result["saved_analysis_id"] = None
    if user is not None and (body.save or body.farm_id is not None):
        with transaction() as conn:
            cur = conn.execute(
                "INSERT INTO analyses (user_id, farm_id, request_json, summary_json) VALUES (?, ?, ?, ?)",
                (user["id"], body.farm_id, json.dumps(farmer, ensure_ascii=False),
                 json.dumps(_summary(result), ensure_ascii=False)),
            )
            # Keep the 50 most recent analyses per user.
            conn.execute("""DELETE FROM analyses WHERE user_id = ? AND id NOT IN (
                              SELECT id FROM analyses WHERE user_id = ? ORDER BY id DESC LIMIT 50)""",
                         (user["id"], user["id"]))
        result["saved_analysis_id"] = cur.lastrowid
    return result


# ------------------------------------------------------------------ farms
def _farm(row) -> Dict[str, Any]:
    return dict(row)


@router.get("/farms")
def list_farms(user: Dict[str, Any] = Depends(current_user)):
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM farms WHERE user_id = ? ORDER BY updated_at DESC, id DESC",
                            (user["id"],)).fetchall()
    return {"farms": [_farm(r) for r in rows]}


def _validate_farm_location(body: FarmIn) -> None:
    from ..services.locations import resolve_location
    try:
        resolve_location(body.district_id, body.upazila_key, body.union_id)
    except LocationError as exc:
        raise api_error(status.HTTP_400_BAD_REQUEST, exc.code, _LOCATION_MSG_BN.get(exc.code, "অবস্থান সঠিক নয়।"), str(exc))


@router.post("/farms", status_code=status.HTTP_201_CREATED)
def create_farm(body: FarmIn, user: Dict[str, Any] = Depends(current_user)):
    _validate_farm_location(body)
    with transaction() as conn:
        count = conn.execute("SELECT COUNT(*) FROM farms WHERE user_id = ?", (user["id"],)).fetchone()[0]
        if count >= 20:
            raise api_error(status.HTTP_400_BAD_REQUEST, "farm_limit",
                            "সর্বোচ্চ ২০টি জমি সংরক্ষণ করা যায়।", "You can save up to 20 farms.")
        cur = conn.execute(
            """INSERT INTO farms (user_id, name, district_id, upazila_key, union_id, land_area_bigha,
                                  past_crop, monoculture_years, priority) VALUES (?,?,?,?,?,?,?,?,?)""",
            (user["id"], body.name, body.district_id, body.upazila_key, body.union_id, body.land_area_bigha,
             body.past_crop, body.monoculture_years, body.priority),
        )
        row = conn.execute("SELECT * FROM farms WHERE id = ?", (cur.lastrowid,)).fetchone()
    return {"farm": _farm(row)}


@router.put("/farms/{farm_id}")
def update_farm(farm_id: int, body: FarmIn, user: Dict[str, Any] = Depends(current_user)):
    _validate_farm_location(body)
    with transaction() as conn:
        cur = conn.execute(
            """UPDATE farms SET name=?, district_id=?, upazila_key=?, union_id=?, land_area_bigha=?, past_crop=?,
                   monoculture_years=?, priority=?, updated_at=datetime('now') WHERE id=? AND user_id=?""",
            (body.name, body.district_id, body.upazila_key, body.union_id, body.land_area_bigha, body.past_crop,
             body.monoculture_years, body.priority, farm_id, user["id"]),
        )
        if cur.rowcount == 0:
            raise api_error(status.HTTP_404_NOT_FOUND, "farm_not_found", "জমিটি পাওয়া যায়নি।", "Farm not found.")
        row = conn.execute("SELECT * FROM farms WHERE id = ?", (farm_id,)).fetchone()
    return {"farm": _farm(row)}


@router.delete("/farms/{farm_id}")
def delete_farm(farm_id: int, user: Dict[str, Any] = Depends(current_user)):
    with transaction() as conn:
        cur = conn.execute("DELETE FROM farms WHERE id = ? AND user_id = ?", (farm_id, user["id"]))
    if cur.rowcount == 0:
        raise api_error(status.HTTP_404_NOT_FOUND, "farm_not_found", "জমিটি পাওয়া যায়নি।", "Farm not found.")
    return {"ok": True}


# ---------------------------------------------------------------- history
@router.get("/analyses")
def list_analyses(limit: int = Query(20, ge=1, le=50), user: Dict[str, Any] = Depends(current_user)):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, farm_id, request_json, summary_json, created_at FROM analyses "
            "WHERE user_id = ? ORDER BY id DESC LIMIT ?", (user["id"], limit)).fetchall()
    return {"analyses": [{"id": r["id"], "farm_id": r["farm_id"], "created_at": r["created_at"],
                          "request": json.loads(r["request_json"]), "summary": json.loads(r["summary_json"])}
                         for r in rows]}


@router.delete("/analyses/{analysis_id}")
def delete_analysis(analysis_id: int, user: Dict[str, Any] = Depends(current_user)):
    with transaction() as conn:
        cur = conn.execute("DELETE FROM analyses WHERE id = ? AND user_id = ?", (analysis_id, user["id"]))
    if cur.rowcount == 0:
        raise api_error(status.HTTP_404_NOT_FOUND, "not_found", "পাওয়া যায়নি।", "Not found.")
    return {"ok": True}
