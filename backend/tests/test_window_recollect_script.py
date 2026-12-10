from datetime import UTC, date, datetime, timedelta
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from bluepulse_backend.db import Base, make_engine
from bluepulse_backend.editorial_models import PaidAttempt, WorkItem
from bluepulse_backend.models import Material, SourceRun
from bluepulse_backend.pipeline import Candidate
from bluepulse_backend.source_collection import SOURCE_REGISTRY, ensure_source


spec = importlib.util.spec_from_file_location("recollect_operator", Path(__file__).resolve().parents[2] / "scripts/recollect-news.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
START = datetime(2026, 11, 30, 16, tzinfo=UTC)
NOW = datetime(2026, 12, 10, 1, tzinfo=UTC)


def test_window_preserves_beijing_midnight_and_date_only_today():
    assert runner.disposition(Candidate("u", "t", published_at=START), START, date(2026, 12, 10), NOW) == "in_window"
    assert runner.disposition(Candidate("u", "t", published_at=START-timedelta(seconds=1)), START, date(2026, 12, 10), NOW) == "outside_window"
    assert runner.disposition(Candidate("u", "t", published_date=date(2026, 12, 10)), START, date(2026, 12, 10), NOW) == "in_window_date_only"
    assert runner.disposition(Candidate("u", "t", published_date=date(2026, 12, 11)), START, date(2026, 12, 10), NOW) == "outside_window"
    assert runner.disposition(Candidate("u", "t"), START, date(2026, 12, 10), NOW) == "date_unverified"


def test_plan_has_no_network_or_database_writes(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(runner, "_client", lambda: pytest.fail("network in dry run"))
    monkeypatch.setattr(runner, "make_engine", lambda: pytest.fail("database in dry run"))
    output = tmp_path / "absent"
    runner.main(["--output", str(output)])
    assert not output.exists()
    assert '"execute": false' in capsys.readouterr().out


def test_capture_supports_actual_suzhou_reader_transport():
    from bluepulse_backend.source_collection import build_adapter
    import httpx
    with httpx.Client(transport=httpx.MockTransport(lambda _: pytest.fail("no network"))) as client:
        adapter = build_adapter(SOURCE_REGISTRY["suzhou-police"], client, max_items=2)
        callback = lambda url, raw: None
        runner.attach_capture(adapter, callback)
        assert adapter.reader.http.on_body is callback


def test_capture_transport_must_not_silently_skip_evidence():
    with pytest.raises(ValueError, match="adapter_evidence_transport_missing"):
        runner.attach_capture(SimpleNamespace(), lambda *_: None)


def test_real_ingest_reuses_revision_and_does_not_force_rejects_to_pass(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'window.db'}")
    Base.metadata.create_all(engine)
    source_spec = SOURCE_REGISTRY["govuk"]
    with Session(engine) as session:
        ensure_source(session, source_spec)
    candidate = Candidate("https://www.gov.uk/government/news/test", "Technical evidence", body="Source evidence. "*30,
                          published_at=datetime(2026, 12, 4, tzinfo=UTC), language="en")
    report = {"window": {"from": START, "through": NOW}, "entries": {"default": {"status": "partial", "proof": {"oldest_at": START}}}}
    runner.apply(engine, source_spec, [candidate], report, "window")
    with Session(engine) as session:
        article = session.scalar(select(Material))
        article.editorial_revision = article.revision
        article.editorial_data = {"label": "BLOCK"}
        article.grouping_status = "complete"
        job = session.scalar(select(WorkItem))
        job.status = "done"
        session.commit()
    runner.apply(engine, source_spec, [candidate], report, "window")
    with Session(engine) as session:
        article = session.scalar(select(Material))
        assert article.revision == 1 and article.editorial_data["label"] == "BLOCK" and not article.public
        assert session.scalar(select(func.count()).select_from(Material)) == 1
        assert session.scalar(select(func.count()).select_from(WorkItem)) == 1
        assert session.scalar(select(func.count()).select_from(SourceRun)) == 2
        assert session.scalar(select(func.count()).select_from(PaidAttempt)) == 0


def test_adapter_failure_keeps_healthy_channel_and_honest_snapshot(tmp_path, monkeypatch):
    class Adapter:
        http = SimpleNamespace()
        def iter_entry_pages(self, entry, start):
            if entry == "failed":
                raise ValueError("blocked")
            self.listing_page_evidence = {"terminal": "truncated", "ordered": True, "newest_at": NOW, "undated": 0}
            yield [Candidate("https://www.gov.uk/test", "Real item", published_at=NOW)], None
        def fetch_detail(self, item):
            return Candidate(item.url, item.title, body="Evidence. "*40, published_at=NOW)
    from contextlib import nullcontext
    monkeypatch.setattr(runner, "_client", lambda: nullcontext(None))
    monkeypatch.setattr(runner, "build_adapter", lambda *_args, **_kwargs: Adapter())
    monkeypatch.setattr(runner, "source_listing_entries", lambda _: {"failed": "a", "healthy": "b"})
    monkeypatch.setattr(runner, "now_utc", lambda: NOW)
    details, report = runner.scan(SOURCE_REGISTRY["govuk"], tmp_path, START, date(2026,12,10), NOW+timedelta(hours=1), 20)
    assert len(details) == 1
    assert report["entries"]["failed"]["status"] == "failed"
    assert report["entries"]["healthy"]["status"] == "partial"


def test_execute_orchestration_on_isolated_empty_source_and_resume_keeps_budget(tmp_path, monkeypatch):
    import json
    from contextlib import nullcontext
    address = f"sqlite:///{tmp_path / 'execute.db'}"
    engine = make_engine(address)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        ensure_source(session, SOURCE_REGISTRY["govuk"])
    monkeypatch.setenv("BLUEPULSE_DATABASE_URL", address)
    for key in ("STARTED_AT", "ENDS_AT", "DAILY_CNY", "TOTAL_CNY"):
        monkeypatch.setenv("BLUEPULSE_TRIAL_" + key, "")
    monkeypatch.setenv("BLUEPULSE_TRANSLATION_ENABLED", "0")
    monkeypatch.setattr(runner, "SOURCE_REGISTRY", {"govuk": SOURCE_REGISTRY["govuk"]})
    monkeypatch.setattr(runner, "load_local_credentials", lambda: ("https://api.deepseek.com", "fixture", "deepseek-flash"))
    monkeypatch.setattr(runner, "_daemon_lock", lambda: nullcontext(object()))
    monkeypatch.setattr(runner, "_client", lambda: pytest.fail("network during isolated test"))
    monkeypatch.setattr(runner, "scan", lambda *args: ([], {"items": [], "entries": {"default": {"status": "complete"}}}))
    output = tmp_path / "output"
    runner.main(["--execute", "--output", str(output)])
    first = json.loads((output / "run.json").read_text(encoding="utf-8"))
    assert first["status"] == "processed"
    runner.main(["--execute", "--output", str(output)])
    second = json.loads((output / "run.json").read_text(encoding="utf-8"))
    assert first["started_at"] == second["started_at"] and first["ends_at"] == second["ends_at"]
    assert json.loads((output / "cost-and-queue.json").read_text(encoding="utf-8"))["attempts"] == 0
