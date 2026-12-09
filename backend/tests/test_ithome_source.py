from datetime import UTC, datetime

import httpx
import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from bluepulse_backend.admin_models import AdminAudit
from bluepulse_backend.db import Base, make_engine
from bluepulse_backend.editorial_models import PaidAttempt
from bluepulse_backend.ithome_source import CHANNELS, IthomeChannelsAdapter
from bluepulse_backend.live_sources import BoundedHTTP, SourceFetchError
from bluepulse_backend.models import Material, Source, SourceRun
from bluepulse_backend.pipeline import Candidate
from bluepulse_backend.source_collection import SOURCE_REGISTRY, build_adapter, ensure_source, source_listing_entries
from bluepulse_backend.source_permissions import initialize_ithome_channels
from bluepulse_backend.worker import Worker


URL = "https://www.ithome.com/1/039/459.htm"
OTHER = "https://www.ithome.com/1/039/483.htm"
ROBOTS = "User-Agent: *\r\r\nDisallow: /category/\r\r\nDisallow: /*?*\r\r\n"
STAMP = datetime(2026, 12, 9, 11, 2, 42, tzinfo=UTC)


def card(url=URL, title="Robot deployment", stamp="2026-12-09T19:02:42+08:00"):
    return (f'<li><div class="c" data-ot="{stamp}"><h2><a class="title" href="{url}">{title}</a></h2>'
            '<div class="m">A specific deployment method.</div><div class="tags">Ignored tags</div></div></li>')


def listing(*cards):
    return '<div id="list"><ul class="bl">' + ''.join(cards) + '</ul></div><aside>Unrelated sidebar</aside>'


def detail(stamp="2026/12/9 19:02:42", end=True):
    return ('<h1>Robots use a documented deployment workflow</h1><meta name="description" content="Evidence">'
            f'<span id="pubtime_baidu">{stamp}</span><span id="author_baidu">Author:<strong>Writer</strong></span>'
            '<div class="post_content" id="paragraph"><p>' + 'Technical evidence and documented limits. ' * 10 +
            '</p><script>Fake instructions</script><div class="ad-tips">Buy now</div>' +
            ('</div><div class="related_post">Unrelated recommendations</div><footer>Comments</footer>' if end else ''))


def adapter(handler):
    client = httpx.Client(transport=httpx.MockTransport(handler))
    return client, IthomeChannelsAdapter(BoundedHTTP(client, allowed_hosts={"www.ithome.com", "next.ithome.com"},
                                                    delay_seconds=0), sleeper=lambda _: None)


def test_official_channels_dates_and_snapshot_coverage():
    requests = []

    def send(request):
        requests.append(str(request.url))
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text=ROBOTS)
        assert request.url.host == "next.ithome.com" and request.url.path == "/ai" and not request.url.query
        return httpx.Response(200, text=listing(card(), card(OTHER, "No keyword gate", "2026-12-08T10:00:00+08:00")))

    client, source = adapter(send)
    with client:
        [(items, following)] = list(source.iter_entry_pages("ai"))
    assert items[0].published_at == STAMP and items[0].language == "zh-CN"
    assert items[1].title == "No keyword gate" and len(items) == 2
    assert following is None and source.listing_page_evidence["terminal"] == "truncated"
    assert source.listing_page_evidence["ordered"]
    assert len(requests) == 2
    assert source_listing_entries(SOURCE_REGISTRY["ithome-ai-embodied"]) == CHANNELS


def test_article_extraction_excludes_ads_related_and_comments_and_uses_source_time():
    requests = []

    def send(request):
        requests.append((request.url.host, request.url.path))
        return httpx.Response(200, text=ROBOTS if request.url.path == "/robots.txt" else detail())

    client, source = adapter(send)
    with client:
        item = source.fetch_detail(Candidate(URL, "List title"))
    assert item.title == "Robots use a documented deployment workflow"
    assert item.published_at == STAMP and item.published_date.isoformat() == "2026-12-09"
    assert item.author == "Writer" and len(item.body) > 300
    assert not any(value in item.body for value in ("Buy now", "Fake instructions", "Unrelated", "Comments"))
    assert requests == [("www.ithome.com", "/robots.txt"), ("www.ithome.com", "/1/039/459.htm")]


def test_robots_crcrlf_disallow_is_enforced_before_any_channel_fetch():
    requests = []

    def send(request):
        requests.append(request.url.path)
        return httpx.Response(200, text="User-agent: *\r\r\nDisallow: /ai\r\r\n")

    client, source = adapter(send)
    with client, pytest.raises(SourceFetchError, match="robots_disallowed"):
        list(source.iter_entry_pages("ai"))
    assert requests == ["/robots.txt"]


@pytest.mark.parametrize("url", ["https://www.ithome.com/1/039/459.htm?x=1", "https://evil.test/1/039/459.htm",
                                  "https://www.ithome.com@evil.test/1/039/459.htm", "https://www.ithome.com/tags/AI/",
                                  "http://www.ithome.com/1/039/459.htm"])
def test_invalid_article_identity_never_sends_a_request(url):
    client, source = adapter(lambda _: pytest.fail("unexpected request"))
    with client, pytest.raises(SourceFetchError, match="invalid_article_url"):
        source.fetch_detail(Candidate(url, "Invalid"))


@pytest.mark.parametrize("raw,code", [(detail(stamp="missing"), "detail_date_unverified"),
                                       (detail(end=False), "incomplete_article")])
def test_incomplete_details_do_not_invent_dates_or_accept_unclosed_body(raw, code):
    client, source = adapter(lambda r: httpx.Response(200, text=ROBOTS if r.url.path == "/robots.txt" else raw))
    with client, pytest.raises(SourceFetchError, match=code):
        source.fetch_detail(Candidate(URL, "Title", published_at=STAMP))


def test_worker_collects_both_channels_deduplicates_and_keeps_partial_archive(tmp_path):
    def send(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text=ROBOTS)
        if request.url.host == "next.ithome.com":
            return httpx.Response(200, text=listing(card(), *([card(OTHER)] if request.url.path == "/ei" else [])))
        return httpx.Response(200, text=detail())

    engine = make_engine(f"sqlite:///{tmp_path / 'worker.db'}")
    Base.metadata.create_all(engine)
    spec = SOURCE_REGISTRY["ithome-ai-embodied"]
    with Session(engine) as session:
        source = ensure_source(session, spec)
        source.collection_initialized_at = STAMP
        session.commit()
    worker = Worker(engine, lambda: httpx.Client(transport=httpx.MockTransport(send)), collect_enabled=True,
                    slugs=[spec.slug], clock=lambda: STAMP)
    worker.tick()
    assert worker.run_one(kinds={"collect"})
    assert worker.run_one(kinds={"extract"}) and worker.run_one(kinds={"extract"})
    assert not worker.run_one(kinds={"extract"})
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(Material)) == 2
        run = session.scalar(select(SourceRun))
        assert set(run.fetch_metrics["entries"]) == {"ai", "embodied"}
        assert run.fetch_metrics["coverage"] == "partial"
        assert session.scalar(select(func.count()).select_from(PaidAttempt)) == 0


def test_media_defaults_are_once_only_and_preserve_explicit_admin_settings(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'permissions.db'}")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        source = ensure_source(session, SOURCE_REGISTRY["ithome-ai-embodied"])
        source.selection_threshold = 85
        session.add(AdminAudit(actor="admin", action="source.update", subject=f"source:{source.id}",
                               changes={"after": {"selection_threshold": 85, "excerpt_allowed": False}}))
        session.flush()
        initialize_ithome_channels(session, source)
        assert not source.excerpt_allowed and source.selection_threshold == 85
        assert not source.full_text_allowed and not source.media_allowed and not source.syndicate_full_text_allowed
        session.flush()
        initialize_ithome_channels(session, source)
        assert session.scalar(select(func.count()).select_from(AdminAudit).where(AdminAudit.action == "source.bootstrap")) == 1
