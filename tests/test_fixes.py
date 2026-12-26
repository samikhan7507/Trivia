import pytest
from backend.services.predictor_service import safety_floor
from backend.core.config import get_settings

OK = dict(consciousness="alert", oxygen_saturation=98, systolic_bp=120, diastolic_bp=78,
          heart_rate=80, respiratory_rate=16, temperature=37.0)


@pytest.mark.parametrize("change", [{"temperature": 34.0}, {"temperature": 41.0},
                                    {"systolic_bp": 250, "diastolic_bp": 150}])
def test_dangerous_values_are_urgent(change):
    assert safety_floor({**OK, **change})[0] >= 2


def test_children_rejected(client, auth, payload):
    assert client.post("/api/v1/predict", json={**payload, "age": 1}, headers=auth).status_code == 422


def test_admin_login_and_lockout(client, auth, monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "admin_email", "a@b.com")
    monkeypatch.setattr(s, "admin_password", "long-test-password")
    r = client.post("/api/v1/auth/admin", json={"email": "a@b.com", "password": "long-test-password"})
    tok = {"Authorization": f"Bearer {r.json()['access_token']}"}
    assert client.get("/api/v1/auth/admin/summary", headers=tok).status_code == 200
    assert client.get("/api/v1/auth/admin/summary", headers=auth).status_code == 403
    bad = {"email": "a@b.com", "password": "no"}
    codes = [client.post("/api/v1/auth/admin", json=bad).status_code for _ in range(6)]
    assert codes[-1] == 429
