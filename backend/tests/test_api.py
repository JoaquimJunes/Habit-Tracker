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


def test_demo_seed_correlations_and_import(client: TestClient):
    seed_res = client.post("/api/demo/seed")
    assert seed_res.status_code == 200
    assert seed_res.json()["habits_inserted"] == 5
    assert seed_res.json()["entries_inserted"] > 100

    # Idempotent re-seed
    seed_again = client.post("/api/demo/seed")
    assert seed_again.status_code == 200
    assert seed_again.json()["habits_inserted"] == 0

    corr = client.get("/api/correlations?window=90d")
    assert corr.status_code == 200
    assert len(corr.json()["pairs"]) == 10  # 5 choose 2

    # Archive & restore first habit
    habits = client.get("/api/habits").json()
    hid = habits[0]["id"]
    assert client.patch(f"/api/habits/{hid}", json={"archived": True}).json()["archived_at"] is not None
    assert len(client.get("/api/habits").json()) == 4
    assert client.patch(f"/api/habits/{hid}", json={"archived": False}).json()["archived_at"] is None
    assert len(client.get("/api/habits").json()) == 5

    # Export and re-import
    exported = client.get("/api/export?format=json").json()
    imp = client.post("/api/import", json=exported)
    assert imp.status_code == 200

