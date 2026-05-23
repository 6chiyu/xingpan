from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_birth_chart_returns_response_envelope():
    response = client.post(
        "/api/v1/birth-chart",
        json={
            "name": "Test User",
            "birth_date": "1996-07-04",
            "birth_time": "09:10",
            "latitude": 31.2304,
            "longitude": 121.4737,
            "timezone_offset": 8,
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["code"] == 0
    assert payload["data"]["profile"]["name"] == "Test User"
    assert payload["data"]["chart"]["lagna_sign"]
    assert isinstance(payload["data"]["chart"]["houses"], list)
    assert len(payload["data"]["chart"]["houses"]) == 12
    assert isinstance(payload["data"]["chart"]["planets"], list)
    assert payload["data"]["panchanga"]["nakshatra"]
    assert payload["data"]["panchanga"]["yoga"]
    assert "required_inputs" in payload["data"]["requirements"]
    assert "mahadasha" in payload["data"]["dasha"]
    assert payload["data"]["meta"]["engine"] in {"jyotishganit", "fallback"}


def test_birth_chart_validates_coordinates():
    response = client.post(
        "/api/v1/birth-chart",
        json={
            "birth_date": "1996-07-04",
            "birth_time": "09:10",
            "latitude": 108,
            "longitude": 121.4737,
            "timezone_offset": 8,
        },
    )

    assert response.status_code == 422


def test_health_endpoint():
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
