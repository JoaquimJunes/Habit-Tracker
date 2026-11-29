from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import random
import sqlite3
import uuid


def seed_demo_data(conn: sqlite3.Connection, as_of: date | None = None, days: int = 90) -> dict[str, int]:
    """Populate realistic 90-day demo habits and entries for analytical exploration."""
    rng = random.Random(42)
    today = as_of or date.today()
    now_iso = datetime.now(timezone.utc).isoformat()
    created_iso = (today - timedelta(days=days)).isoformat() + "T08:00:00+00:00"

    demo_habits = [
        {
            "id": str(uuid.uuid5(uuid.NAMESPACE_DNS, "demo.deep-work")),
            "name": "Deep Work",
            "description": "Uninterrupted cognitive work block without messaging or feeds.",
            "category": "Focus",
            "tracking_type": "quantitative",
            "unit": "min",
            "reference_target": 90.0,
            "target_days_per_week": 5,
        },
        {
            "id": str(uuid.uuid5(uuid.NAMESPACE_DNS, "demo.reading")),
            "name": "Technical & Non-Fiction Reading",
            "description": "Focused reading with brief marginal notes.",
            "category": "Learning",
            "tracking_type": "quantitative",
            "unit": "pages",
            "reference_target": 25.0,
            "target_days_per_week": 6,
        },
        {
            "id": str(uuid.uuid5(uuid.NAMESPACE_DNS, "demo.running")),
            "name": "Zone 2 Running",
            "description": "Aerobic base run at conversational heart rate.",
            "category": "Fitness",
            "tracking_type": "quantitative",
            "unit": "km",
            "reference_target": 5.0,
            "target_days_per_week": 4,
        },
        {
            "id": str(uuid.uuid5(uuid.NAMESPACE_DNS, "demo.mobility")),
            "name": "Morning Mobility",
            "description": "10-minute joint mobility and posture routine.",
            "category": "Health",
            "tracking_type": "binary",
            "unit": None,
            "reference_target": None,
            "target_days_per_week": 7,
        },
        {
            "id": str(uuid.uuid5(uuid.NAMESPACE_DNS, "demo.caffeine")),
            "name": "No Caffeine After 14:00",
            "description": "Protect sleep architecture by cutting stimulants early.",
            "category": "Sleep",
            "tracking_type": "binary",
            "unit": None,
            "reference_target": None,
            "target_days_per_week": 7,
        },
    ]

    habits_inserted = 0
    entries_inserted = 0

    for h in demo_habits:
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO habits (
                id, name, description, category, tracking_type,
                unit, reference_target, target_days_per_week, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                h["id"],
                h["name"],
                h["description"],
                h["category"],
                h["tracking_type"],
                h["unit"],
                h["reference_target"],
                h["target_days_per_week"],
                created_iso,
            ),
        )
        habits_inserted += cur.rowcount

    for offset in range(days):
        d = today - timedelta(days=days - 1 - offset)
        d_str = d.isoformat()
        wd = d.weekday()  # 0=Mon .. 6=Sun
        progress = offset / max(1, days - 1)  # 0.0 -> 1.0 over 90 days

        # 1. Morning Mobility (high adherence, slightly lower on weekends)
        mob_prob = 0.88 if wd < 5 else 0.72
        mob_done = rng.random() < (mob_prob + 0.06 * progress)
        if mob_done:
            cur = conn.execute(
                "INSERT OR IGNORE INTO habit_entries (id, habit_id, entry_date, value, note, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), demo_habits[3]["id"], d_str, 1.0, None, now_iso),
            )
            entries_inserted += cur.rowcount

        # 2. No Caffeine After 14:00
        caf_done = rng.random() < (0.65 + 0.18 * progress)
        if caf_done:
            cur = conn.execute(
                "INSERT OR IGNORE INTO habit_entries (id, habit_id, entry_date, value, note, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), demo_habits[4]["id"], d_str, 1.0, None, now_iso),
            )
            entries_inserted += cur.rowcount

        # 3. Deep Work (stronger on weekdays, positively correlated with Morning Mobility, improving over time)
        if wd < 5 or rng.random() < 0.35:
            base = 55 + 45 * progress + (12 if mob_done else -8)
            val = max(15.0, round(rng.gauss(base, 18), 0))
            cur = conn.execute(
                "INSERT OR IGNORE INTO habit_entries (id, habit_id, entry_date, value, note, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), demo_habits[0]["id"], d_str, val, None, now_iso),
            )
            entries_inserted += cur.rowcount

        # 4. Reading (positively correlated with No Caffeine After 14:00)
        if rng.random() < (0.72 + (0.12 if caf_done else -0.10)):
            base_pages = 16 + 10 * progress + (5 if caf_done else 0)
            pages = max(5.0, round(rng.gauss(base_pages, 6), 0))
            cur = conn.execute(
                "INSERT OR IGNORE INTO habit_entries (id, habit_id, entry_date, value, note, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), demo_habits[1]["id"], d_str, pages, None, now_iso),
            )
            entries_inserted += cur.rowcount

        # 5. Running (Mon/Wed/Fri/Sun pattern)
        if wd in (0, 2, 4, 6) and rng.random() < 0.82:
            km = max(2.5, round(rng.gauss(4.2 + 2.0 * progress, 0.9), 1))
            cur = conn.execute(
                "INSERT OR IGNORE INTO habit_entries (id, habit_id, entry_date, value, note, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), demo_habits[2]["id"], d_str, km, None, now_iso),
            )
            entries_inserted += cur.rowcount

    return {"habits_inserted": habits_inserted, "entries_inserted": entries_inserted}
