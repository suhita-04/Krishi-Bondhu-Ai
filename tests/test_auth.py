"""Sign up / sign in / farms / history / security."""

from backend.core.security import normalize_phone, hash_password, verify_password


def signup(c, phone="01712345678", password="dhan2026", name="Rahim"):
    return c.post("/api/auth/signup", json={"name": name, "phone": phone, "password": password})


def test_phone_normalisation():
    assert normalize_phone("01712345678") == "01712345678"
    assert normalize_phone("+880 1712-345678") == "01712345678"
    assert normalize_phone("০১৭১২৩৪৫৬৭৮") == "01712345678"
    assert normalize_phone("8801712345678") == "01712345678"
    assert normalize_phone("01212345678") is None
    assert normalize_phone("12345") is None


def test_password_hashing():
    h = hash_password("dhan2026")
    assert h.startswith("scrypt$") and "dhan2026" not in h
    assert verify_password("dhan2026", h)
    assert not verify_password("wrong", h)
    assert hash_password("dhan2026") != h  # salted


def test_signup_login_logout_flow(fresh_client):
    c = fresh_client
    assert c.get("/api/auth/me").json() == {"user": None}
    r = signup(c, phone="01811111111")
    assert r.status_code == 201
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie
    assert "password" not in r.text.lower()
    assert c.get("/api/auth/me").json()["user"]["phone"] == "01811111111"

    assert c.post("/api/auth/logout").status_code == 200
    assert c.get("/api/auth/me").json()["user"] is None
    assert c.get("/api/farms").status_code == 401

    bad = c.post("/api/auth/login", json={"phone": "01811111111", "password": "nope-nope"})
    assert bad.status_code == 401
    good = c.post("/api/auth/login", json={"phone": "+8801811111111", "password": "dhan2026"})
    assert good.status_code == 200
    assert c.get("/api/auth/me").json()["user"]["name"] == "Rahim"


def test_duplicate_and_weak_signup(fresh_client):
    assert signup(fresh_client, phone="01822222222").status_code == 201
    dup = signup(fresh_client, phone="01822222222")
    assert dup.status_code == 409 and dup.json()["detail"]["code"] == "phone_taken"
    weak = signup(fresh_client, phone="01833333333", password="123456")
    assert weak.status_code == 400 and weak.json()["detail"]["code"] == "password_too_common"
    bad_phone = signup(fresh_client, phone="0123")
    assert bad_phone.status_code in (400, 422)


def test_login_rate_limit(fresh_client):
    signup(fresh_client, phone="01844444444")
    fresh_client.post("/api/auth/logout")
    for _ in range(5):
        fresh_client.post("/api/auth/login", json={"phone": "01844444444", "password": "wrongwrong"})
    blocked = fresh_client.post("/api/auth/login", json={"phone": "01844444444", "password": "dhan2026"})
    assert blocked.status_code == 429


def test_tampered_token_rejected(fresh_client):
    signup(fresh_client, phone="01855555555")
    fresh_client.cookies.set("kb_session", "eyJhbGciOiJub25lIn0.eyJzdWIiOiIxIn0.")
    assert fresh_client.get("/api/auth/me").json()["user"] is None


def test_password_change_signs_out_other_devices(fresh_client, client):
    signup(fresh_client, phone="01866666666")
    other = fresh_client.cookies.get("kb_session")
    r = fresh_client.post("/api/auth/change-password", json={"current_password": "dhan2026", "new_password": "notun-pass-9"})
    assert r.status_code == 200
    assert fresh_client.get("/api/auth/me").json()["user"] is not None  # this device got a new cookie
    client.cookies.set("kb_session", other)
    assert client.get("/api/auth/me").json()["user"] is None          # old token is dead
    client.cookies.clear()


def test_farms_and_history_are_private(fresh_client):
    from fastapi.testclient import TestClient
    from backend.main import app

    signup(fresh_client, phone="01877777777")
    farm = fresh_client.post("/api/farms", json={
        "name": "বাড়ির পাশের জমি", "district_id": "rangpur", "land_area_bigha": 3,
        "past_crop": "boro_rice", "monoculture_years": 4, "priority": "soil_health"}).json()["farm"]
    r = fresh_client.post("/api/analyze", json={"region_id": "rangpur", "farm_id": farm["id"], "past_crop": "boro_rice"})
    assert r.status_code == 200 and r.json()["saved_analysis_id"]
    hist = fresh_client.get("/api/analyses").json()["analyses"]
    assert len(hist) == 1 and hist[0]["farm_id"] == farm["id"]

    with TestClient(app) as intruder:
        signup(intruder, phone="01888888888")
        assert intruder.get("/api/farms").json()["farms"] == []
        assert intruder.delete(f"/api/farms/{farm['id']}").status_code == 404
        assert intruder.post("/api/analyze", json={"region_id": "rangpur", "farm_id": farm["id"]}).status_code == 404

    upd = fresh_client.put(f"/api/farms/{farm['id']}", json={**{k: farm[k] for k in (
        "name", "district_id", "past_crop", "monoculture_years", "priority")}, "land_area_bigha": 5})
    assert upd.status_code == 200 and upd.json()["farm"]["land_area_bigha"] == 5
    assert fresh_client.delete(f"/api/farms/{farm['id']}").status_code == 200
    assert fresh_client.delete("/api/auth/me").status_code == 200
    assert fresh_client.get("/api/auth/me").json()["user"] is None


def test_cross_origin_post_blocked(client):
    r = client.post("/api/auth/login", json={"phone": "01712345678", "password": "x"},
                    headers={"Origin": "https://evil.example"})
    assert r.status_code == 403


def test_security_headers(client):
    page = client.get("/")
    assert page.status_code == 200
    assert "content-security-policy" in page.headers
    assert page.headers["x-frame-options"] == "DENY"
    assert client.get("/api/health").headers["cache-control"] == "no-store"


def test_secret_never_exposed(client, monkeypatch):
    """The NASA key must never be returned by any endpoint."""
    from backend.core import config
    monkeypatch.setattr(config.settings, "nasa_api_key", "SECRET-NASA-KEY-123", raising=False)
    for path in ["/api/health", "/api/crops", "/api/hierarchy", "/api/models-metadata", "/"]:
        assert "SECRET-NASA-KEY-123" not in client.get(path).text
    r = client.post("/api/analyze", json={"region_id": "rangpur"})
    assert "SECRET-NASA-KEY-123" not in r.text
