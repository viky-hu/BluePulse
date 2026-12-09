from datetime import UTC, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from bluepulse_backend.collection_flow import adapt_intervals, schedule_after_fetch
from bluepulse_backend.trial_budget import next_collection_at


BEIJING = timezone(timedelta(hours=8))


def at(day, clock):
    return datetime.fromisoformat(f"2026-12-{day:02d}T{clock}:00").replace(tzinfo=BEIJING)


@pytest.mark.parametrize("day,start,end", [
    (1, "08:00", "08:45"), (1, "08:50", "10:50"),
    (1, "10:00", "12:00"), (1, "11:00", "12:00"),
    (1, "11:30", "12:15"), (1, "13:30", "15:30"),
    (1, "17:30", "18:15"), (1, "18:00", "18:45"),
    (5, "10:00", "10:45"), (6, "15:00", "15:45"),
])
def test_trial_cadence_rechecks_peak_boundaries_and_weekends(day, start, end):
    result = next_collection_at(at(day, start))
    assert result == at(day, end)
    assert result.tzinfo is UTC


def test_boundary_due_time_keeps_utc_when_persisted_to_sqlite(tmp_path, monkeypatch):
    from sqlalchemy.orm import Session
    from bluepulse_backend.db import Base, make_engine
    from bluepulse_backend.models import Source

    enable(monkeypatch)
    engine = make_engine(f"sqlite:///{tmp_path / 'schedule.db'}")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        source = Source(slug="fixture", name="Fixture", allowed_hosts=["example.test"])
        session.add(source)
        schedule_after_fetch(source, at(2, "10:27"), success=True)
        session.commit()
        identifier = source.id
    with Session(engine) as session:
        due = session.get(Source, identifier).next_fetch_at
        assert due.replace(tzinfo=UTC) == at(2, "12:00")


def enable(monkeypatch):
    for key, value in {"STARTED_AT": at(1, "00:00").isoformat(), "ENDS_AT": at(4, "00:00").isoformat(),
                       "DAILY_CNY": "10", "TOTAL_CNY": "30"}.items():
        monkeypatch.setenv("BLUEPULSE_TRIAL_" + key, value)


def test_trial_overrides_adaptation_but_keeps_backoff_and_retry_after(monkeypatch):
    enable(monkeypatch)
    source = SimpleNamespace(interval_minutes=15, collection_failures=0)
    schedule_after_fetch(source, at(1, "10:00"), success=True)
    assert source.interval_minutes == 120 and source.next_fetch_at == at(1, "12:00")
    schedule_after_fetch(source, at(1, "18:00"), success=True)
    assert source.interval_minutes == 45 and source.next_fetch_at == at(1, "18:45")
    schedule_after_fetch(source, at(1, "10:00"), success=False, error="timeout")
    assert source.next_fetch_at == at(1, "12:00")
    source.collection_failures = 6
    schedule_after_fetch(source, at(1, "10:00"), success=False, error="timeout")
    assert source.next_fetch_at == at(1, "16:00")
    schedule_after_fetch(source, at(1, "18:00"), success=True, retry_after=10800)
    assert source.next_fetch_at == at(1, "21:00")
    assert adapt_intervals(None, at(1, "04:30"), []) == 0


def test_ordinary_launch_keeps_source_interval(monkeypatch):
    for name in ("STARTED_AT", "ENDS_AT", "DAILY_CNY", "TOTAL_CNY"):
        monkeypatch.delenv("BLUEPULSE_TRIAL_" + name, raising=False)
    source = SimpleNamespace(interval_minutes=60, collection_failures=0)
    schedule_after_fetch(source, at(1, "10:00"), success=True)
    assert source.next_fetch_at == at(1, "11:00")
