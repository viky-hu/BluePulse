from contextlib import nullcontext
from datetime import UTC, datetime, timedelta
import json
from types import SimpleNamespace

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from bluepulse_backend import cli, worker as worker_module
from bluepulse_backend.db import Base, make_engine
from bluepulse_backend.live_sources import BoundedHTTP, GovUkAdapter, SourceFetchError
from bluepulse_backend.models import Source, SourceRun
from bluepulse_backend.editorial_models import WorkItem
from bluepulse_backend.pipeline import Candidate
from bluepulse_backend.police_science_source import HOST as SCIENCE_HOST, PoliceScienceAdapter
from bluepulse_backend.source_collection import SOURCES, ensure_source
from bluepulse_backend.spf_source import HOST, SpfPoliceLifeAdapter


def test_bootstrap_registers_cities_without_granting_unapproved_permissions(tmp_path, monkeypatch):
    monkeypatch.setenv("BLUEPULSE_DATABASE_URL", f"sqlite:///{tmp_path / 'bootstrap.db'}")
    cli.initialize(local_live=True)
    engine = make_engine()
    with Session(engine) as session:
        sources = list(session.scalars(select(Source).where(Source.enabled.is_(True))))
        assert len(sources) == 17
        media = next(source for source in sources if source.slug == "ithome-ai-embodied")
        assert media.excerpt_allowed and media.tier == "T2" and media.selection_threshold == 76
        assert not media.full_text_allowed and not media.media_allowed
        for source in sources:
            if source.slug in {"nanjing-police", "suzhou-police"}:
                assert not source.full_text_allowed and not source.excerpt_allowed
        assert not session.scalar(select(Source).where(Source.slug == "ccgp-policing-tech")).enabled


def test_cancelled_statistics_do_not_defer_to_original_future_release():
    payload = {"title": "Cancelled", "details": {"cancelled_at": "2026-12-01T11:30:59Z",
               "release_timestamp": "2099-12-31T23:59:59Z"}}
    adapter = GovUkAdapter(SimpleNamespace(get=lambda _: json.dumps(payload).encode()))
    candidate = Candidate("https://www.gov.uk/government/statistics/announcements/test", "Cancelled")
    with pytest.raises(SourceFetchError, match="statistics_cancelled"):
        adapter.fetch_detail(candidate)
    del payload["details"]["cancelled_at"]
    with pytest.raises(SourceFetchError, match="statistics_not_yet_released"):
        adapter.fetch_detail(candidate)


def test_worker_finishes_cancelled_detail_without_retry(tmp_path, monkeypatch):
    from bluepulse_backend.collection_flow import admit_page
    from bluepulse_backend.models import Discovery

    now = datetime(2026, 12, 1, 12, tzinfo=UTC)

    class Adapter:
        def fetch_detail(self, candidate):
            raise SourceFetchError("statistics_cancelled")

    monkeypatch.setattr(worker_module, "build_adapter", lambda *_args, **_kw: Adapter())
    engine = make_engine(f"sqlite:///{tmp_path / 'cancelled.db'}")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        source = ensure_source(session, SOURCES["govuk"])
        run = SourceRun(source_id=source.id)
        session.add(run)
        session.flush()
        admit_page(session, source, run, [Candidate("https://www.gov.uk/government/statistics/announcements/test",
                                                  "Cancelled", published_at=now)], now, {})
        session.commit()
    worker = worker_module.Worker(engine, lambda: nullcontext(SimpleNamespace()), clock=lambda: now, collect_enabled=True)
    assert worker.run_one(kinds={"extract"})
    assert not worker.run_one(kinds={"extract"})
    with Session(engine) as session:
        job = session.scalar(select(WorkItem).where(WorkItem.kind == "extract"))
        assert job.status == "done" and job.result["status"] == "cancelled" and job.attempts == 1
        assert session.scalar(select(Discovery)).reason_code == "statistics_cancelled"


def test_police_life_channel_items_without_title_keywords_reach_details():
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /api/")
        return httpx.Response(200, text='<a href="/Media-Hub/Police-Life/2026/12/UAV-Unit">UAV Unit</a>'
                             '<a href="/Media-Hub/Police-Life/2026/12/Field-Team">Field Team</a>')
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        adapter = SpfPoliceLifeAdapter(BoundedHTTP(client, allowed_hosts={HOST}), sleeper=lambda _: None)
        pages = list(adapter.iter_listing_pages())
    assert [item.title for item in pages[0][0]] == ["UAV Unit", "Field Team"]
    assert adapter.listing_page_evidence["terminal"] == "truncated"


def test_science_fallback_keeps_listing_cause_and_html_sitemap_diagnostic():
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        return httpx.Response(200, text='<html><script>const pwdLabel="wsidchk"; const check="webdriver";</script></html>')
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        adapter = PoliceScienceAdapter(BoundedHTTP(client, allowed_hosts={SCIENCE_HOST}), sleeper=lambda _: None)
        with pytest.raises(SourceFetchError, match="sitemap_returned_html"):
            list(adapter.iter_entry_pages("default"))
    assert adapter.diagnostics["listing_error"] == "source_access_challenge"
    assert adapter.diagnostics["sitemap_format"] == "html"


def test_missing_checkpoint_keeps_original_admission_floor_after_long_downtime(tmp_path, monkeypatch):
    now = datetime(2026, 12, 1, 12, tzinfo=UTC)
    initialized = now - timedelta(days=5)

    class Adapter:
        listing_entries = {"default": "https://www.gov.uk/list"}

        def iter_entry_pages(self, entry, *, start):
            self.listing_page_evidence = {"terminal": "truncated", "ordered": False, "undated": 0}
            yield [], None

    monkeypatch.setattr(worker_module, "build_adapter", lambda *_args, **_kw: Adapter())
    engine = make_engine(f"sqlite:///{tmp_path / 'recovery.db'}")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        ensure_source(session, SOURCES["govuk"]).collection_initialized_at = initialized
        session.commit()
    worker = worker_module.Worker(engine, lambda: nullcontext(SimpleNamespace()), clock=lambda: now,
                                  slugs=["govuk"], collect_enabled=True)
    worker.tick()
    assert worker.run_one(kinds={"collect"})
    with Session(engine) as session:
        run = session.scalar(select(SourceRun))
        assert run.fetch_metrics["entries"]["default"]["window_start"] == (initialized - timedelta(hours=48)).isoformat()
