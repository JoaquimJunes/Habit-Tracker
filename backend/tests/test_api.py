from fastapi.testclient import TestClient
import pytest

from app.main import create_app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_habits.db"
    monkeypatch.setenv("HABIT_DB_PATH", str(db_file))
    app = create_app()
    return TestClient(app)


def test_crud_log_analytics_and_export(client: TestClient):
    # Create quantitative habit
    res = client.post(
        "/api/habits",
        json={
            "name": "Deep Work",
            "category": "Focus",
            "tracking_type": "quantitative",
            "unit": "min",
            "reference_target": 60,
            "target_days_per_week": 5,
        },
    )
    assert res.status_code == 201
    habit_id = res.json()["id"]

    # Upsert entry twice for same date (should update, not duplicate)
    r1 = client.put(
        f"/api/habits/{habit_id}/entries/2026-11-28",
        json={"value": 45, "note": "Morning session"},
    )
    assert r1.status_code == 200
    r2 = client.put(
        f"/api/habits/{habit_id}/entries/2026-11-28",
        json={"value": 75, "note": "Morning + afternoon"},
    )
    assert r2.status_code == 200
    assert r2.json()["value"] == 75.0

    # List entries for date
    entries = client.get("/api/entries?date=2026-11-28").json()
    assert len(entries) == 1
    assert entries[0]["note"] == "Morning + afternoon"

    # Analytics endpoint
    ana = client.get(f"/api/habits/{habit_id}/analytics?window=30d&as_of=2026-11-29").json()
    assert ana["stats"]["total_value"] == 75.0
    assert ana["stats"]["active_days"] == 1

    # Overview endpoint
    ov = client.get("/api/overview?as_of=2026-11-29").json()
    assert len(ov["habits"]) == 1
    assert ov["habits"][0]["total_volume_30d"] == 75.0

    # Export CSV & JSON
    csv_res = client.get("/api/export?format=csv")
    assert csv_res.status_code == 200
    assert "Deep Work" in csv_res.text

    json_res = client.get("/api/export?format=json")
    assert json_res.status_code == 200
    assert len(json_res.json()["entries"]) == 1
