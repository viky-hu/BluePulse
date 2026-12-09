"""Explicit, bounded source collection with an optional capped model pass."""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from urllib.robotparser import RobotFileParser

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from .ccgp_source import CcgpAdapter, HOST as CCGP_HOST, USER_AGENT
from .db import make_engine
from .live_sources import BoundedHTTP, GovUkAdapter, NistRssAdapter, SourceFetchError
from .live_model import DEFAULT_MODEL_ENV, LiveAnalyzer, load_local_credentials, model_listed
from .model_processing import process_model_batch
from .models import Source
from .operations import source_funnel
from .pipeline import SourceAdapter, ingest
from .source_expansion import BoundedHtmlSourceAdapter, SITES
from .top5_probe import HtmlEvidenceProbe, JIANGSU_LIST, NPCC_LIST
from .htx_source import HtxNewsAdapter, LISTING as HTX_LISTING
from .police_science_source import PoliceScienceAdapter
from .statescoop_source import StateScoopAdapter
from .europol_source import EuropolNewsAdapter
from .spf_source import SpfPoliceLifeAdapter
from .nanjing_source import NanjingPoliceAdapter
from .suzhou_source import SuzhouPoliceAdapter
from .ithome_source import IthomeChannelsAdapter


@dataclass(frozen=True)
class SourceSpec:
    slug: str
    name: str
    host: str
    country_code: str | None
    region: str
    language: str
    topics: tuple[str, ...]
    kind: str
    source_type: str = "official"
    enabled: bool = True

    @property
    def tier(self) -> str:
        return "T1" if self.source_type == "official" else "T2"


SOURCES = {
    "govuk": SourceSpec("govuk", "GOV.UK Home Office", "www.gov.uk", "GB", "foreign", "en",
                        ("policing", "policy-standards"), "govuk_api"),
    "ccgp-policing-tech": SourceSpec("ccgp-policing-tech", "中国政府采购网警务科技公告",
                                     CCGP_HOST, "CN", "domestic", "zh",
                                     ("policing", "procurement-projects"), "ccgp_html", enabled=False),
    "nist-public-safety": SourceSpec("nist-public-safety", "NIST Public Safety", "www.nist.gov",
                                     "US", "foreign", "en", ("public-safety-tech", "research"), "nist_rss"),
    "nist-forensic-science": SourceSpec("nist-forensic-science", "NIST Forensic Science", "www.nist.gov",
                                       "US", "foreign", "en", ("public-safety-tech", "research"), "nist_forensic_rss"),
    "nist-information-technology": SourceSpec("nist-information-technology", "NIST Information Technology",
                                               "www.nist.gov", "US", "foreign", "en",
                                               ("public-safety-tech", "cybersecurity", "artificial-intelligence"),
                                               "nist_it_rss"),
    "nist-standards": SourceSpec("nist-standards", "NIST Standards", "www.nist.gov", "US", "foreign",
                                 "en", ("policy-standards", "research"), "nist_standards_rss"),
    "htx-news": SourceSpec("htx-news", "HTX News", "www.htx.gov.sg", "SG", "foreign", "en",
                           ("policing", "public-safety-tech", "artificial-intelligence"), "htx_news"),
    "police-science": SourceSpec("police-science", "Police Science & Technology", "science.police.uk",
                                 "GB", "foreign", "en",
                                 ("policing", "public-safety-tech", "research"), "police_science"),
    "npcc": SourceSpec("npcc", "NPCC News", "news.npcc.police.uk", "GB", "foreign", "en",
                       ("policing", "public-safety-tech"), "npcc_html"),
    "jiangsu-police": SourceSpec("jiangsu-police", "江苏省公安厅警务动态", "gat.jiangsu.gov.cn",
                                 "CN", "domestic", "zh", ("policing", "public-safety-tech"),
                                 "jiangsu_html"),
    "police-digital-service": SourceSpec("police-digital-service", "Police Digital Service",
                                         "pds.police.uk", "GB", "foreign", "en",
                                         ("policing", "public-safety-tech", "cybersecurity"), "pds_html"),
    "biometric-update-law-enforcement": SourceSpec(
        "biometric-update-law-enforcement", "Biometric Update Law Enforcement",
        "www.biometricupdate.com", None, "foreign", "en",
        ("policing", "public-safety-tech"), "biometric_html", "media"),
    "statescoop-law-enforcement-tech": SourceSpec(
        "statescoop-law-enforcement-tech", "StateScoop Law Enforcement Technology",
        "statescoop.com", "US", "foreign", "en",
        ("policing", "public-safety-tech", "artificial-intelligence"), "statescoop_rss", "media"),
    "europol-news": SourceSpec("europol-news", "Europol Newsroom", "www.europol.europa.eu",
                                None, "foreign", "en",
                                ("policing", "public-safety-tech", "cybersecurity"), "europol_rss"),
    "spf-police-life": SourceSpec("spf-police-life", "Singapore Police Force Police Life",
                                  "www.police.gov.sg", "SG", "foreign", "en",
                                  ("policing", "public-safety-tech", "cybersecurity"), "spf_police_life"),
}

# Additional requested collectors do not inherit the built-in full-text grants.
# IT Home's media excerpts use their own once-only local publication profile.
SOURCE_REGISTRY = {
    **SOURCES,
    "ithome-ai-embodied": SourceSpec("ithome-ai-embodied", "IT之家·人工智能与具身智能", "www.ithome.com",
                                     "CN", "domestic", "zh-CN", ("artificial-intelligence", "embodied"),
                                     "ithome_channels", "media"),
    "nanjing-police": SourceSpec("nanjing-police", "南京市公安局警务动态", "gaj.nanjing.gov.cn",
                                 "CN", "domestic", "zh", ("policing", "public-safety-tech"), "nanjing_html"),
    "suzhou-police": SourceSpec("suzhou-police", "苏州市公安局警务动态", "gonganju.suzhou.gov.cn",
                               "CN", "domestic", "zh", ("policing", "public-safety-tech"), "suzhou_html"),
}


_NIST_FEEDS = {
    "nist_rss": NistRssAdapter.FEED,
    "nist_forensic_rss": "https://www.nist.gov/news-events/forensic%20science/rss.xml",
    "nist_it_rss": "https://www.nist.gov/news-events/information%20technology/rss.xml",
    "nist_standards_rss": "https://www.nist.gov/news-events/standards/rss.xml",
}
_NIST_TOPIC_IDS = {
    "nist_rss": ("249461", "249331", "249316"),
    "nist_forensic_rss": ("248616",),
    "nist_it_rss": ("249421",),
    "nist_standards_rss": ("249341", "249391", "249371"),
}

_LISTING_ENTRIES = {
    "ithome_channels": IthomeChannelsAdapter.listing_entries,
    "ccgp_html": CcgpAdapter.listing_entries,
    "govuk_api": GovUkAdapter.listing_entries,
    "europol_rss": EuropolNewsAdapter.listing_entries,
    "statescoop_rss": StateScoopAdapter.listing_entries,
    "htx_news": {"default": HTX_LISTING},
    "police_science": PoliceScienceAdapter.listing_entries,
    "spf_police_life": SpfPoliceLifeAdapter.listing_entries,
    "npcc_html": {"default": NPCC_LIST},
    "jiangsu_html": {"default": JIANGSU_LIST},
    "nanjing_html": NanjingPoliceAdapter.listing_entries,
    "suzhou_html": SuzhouPoliceAdapter.listing_entries,
    "pds_html": {"default": SITES["pds"].listing},
    "biometric_html": {"default": SITES["biometric"].listing},
    **{kind: NistRssAdapter.configured_entries(url, _NIST_TOPIC_IDS[kind]) for kind, url in _NIST_FEEDS.items()},
}


def source_listing_entries(spec: SourceSpec) -> dict[str, str]:
    return dict(_LISTING_ENTRIES[spec.kind])


class _EntryRobotsAdapter:
    """Use the same robots gate for preview, ingest, and source audit."""

    def __init__(self, wrapped: SourceAdapter, client: httpx.Client, host: str):
        self.wrapped, self.client, self.host = wrapped, client, host
        self.robots_status: int | None = None
        self._guarded = False

    def __getattr__(self, name: str):
        return getattr(self.wrapped, name)

    @property
    def diagnostics(self) -> dict:
        return {**getattr(self.wrapped, "diagnostics", {}), "robots_status": self.robots_status}

    def _guard(self, url=None):
        if not self._guarded:
            try:
                raw = BoundedHTTP(self.client, allowed_hosts={self.host}).get(
                    f"https://{self.host}/robots.txt", accept="text/plain")
                self.robots_status = 200
            except SourceFetchError as exc:
                if exc.code != "http_404":
                    raise
                raw, self.robots_status = b"", 404
            policy = RobotFileParser()
            policy.parse(raw.decode("utf-8-sig", "replace").splitlines())
            delay = policy.crawl_delay(USER_AGENT) or 0
            entry = url or getattr(self.wrapped, "SEARCH", None) or self.wrapped.feed
            if delay > 10 or not policy.can_fetch(USER_AGENT, entry):
                raise SourceFetchError("robots_disallowed_or_delayed")
            self.wrapped.http.delay_seconds = max(self.wrapped.http.delay_seconds, delay)

            def guard(request: httpx.Request) -> None:
                if (request.url.host == self.host and request.url.path != "/robots.txt"
                        and not policy.can_fetch(USER_AGENT, str(request.url))):
                    raise SourceFetchError("robots_disallowed")

            self.client.event_hooks["request"].append(guard)
            self._guarded = True

    def candidates(self):
        self._guard()
        return self.wrapped.candidates()

    def list_candidates(self, *, first_import=False):
        self._guard()
        return self.wrapped.list_candidates(first_import=first_import)

    def iter_listing_pages(self, *, start=0):
        self._guard()
        paged = getattr(self.wrapped, "iter_listing_pages", None)
        if paged:
            yield from paged(start=start)
        else:
            yield self.wrapped.list_candidates(), None

    def iter_entry_pages(self, entry, *, start=0):
        self._guard(self.wrapped.listing_entries[entry])
        yield from self.wrapped.iter_entry_pages(entry, start=start)

    def fetch_detail(self, candidate):
        # A known detail still gets its own current robots check in a new client.
        self._guard(candidate.url)
        return self.wrapped.fetch_detail(candidate)


def build_adapter(spec: SourceSpec, client: httpx.Client, *, max_items: int) -> SourceAdapter:
    if not spec.enabled:
        raise ValueError("source_disabled_by_project_policy")
    if spec.kind == "ithome_channels":
        return IthomeChannelsAdapter(BoundedHTTP(client, allowed_hosts={spec.host, "next.ithome.com"},
                                                 max_bytes=1_000_000, delay_seconds=0.3), max_items=max_items)
    http = BoundedHTTP(client, allowed_hosts={spec.host}, delay_seconds=0.3,
                       max_bytes=1_000_000 if spec.kind == "govuk_api" else 300_000)
    if spec.kind == "govuk_api":
        return _EntryRobotsAdapter(GovUkAdapter(http, max_items=max_items), client, spec.host)
    if spec.kind == "ccgp_html":
        return CcgpAdapter(http, max_items=max_items)
    if spec.kind in _NIST_FEEDS:
        return _EntryRobotsAdapter(NistRssAdapter(
            http, max_items=max_items, feed=_NIST_FEEDS[spec.kind],
            focused=spec.kind in {"nist_it_rss", "nist_standards_rss"}, topic_ids=_NIST_TOPIC_IDS[spec.kind]),
            client, spec.host)
    if spec.kind == "htx_news":
        return HtxNewsAdapter(BoundedHTTP(client, allowed_hosts={spec.host}, max_bytes=1_000_000,
                                          delay_seconds=0.3), max_items=max_items)
    if spec.kind == "police_science":
        return PoliceScienceAdapter(BoundedHTTP(client, allowed_hosts={spec.host}, max_bytes=1_000_000,
                                                delay_seconds=0.3), max_items=max_items)
    if spec.kind == "statescoop_rss":
        return StateScoopAdapter(BoundedHTTP(client, allowed_hosts={spec.host}, max_bytes=500_000,
                                             delay_seconds=0.3), max_items=max_items)
    if spec.kind == "europol_rss":
        return EuropolNewsAdapter(BoundedHTTP(client, allowed_hosts={spec.host}, max_bytes=1_000_000,
                                               delay_seconds=0.3), max_items=max_items)
    if spec.kind == "spf_police_life":
        return SpfPoliceLifeAdapter(BoundedHTTP(client, allowed_hosts={spec.host}, max_bytes=500_000,
                                                delay_seconds=0.3), max_items=max_items)
    if spec.kind == "nanjing_html":
        return NanjingPoliceAdapter(http, max_items=max_items)
    if spec.kind == "suzhou_html":
        return SuzhouPoliceAdapter(http, max_items=max_items)
    if spec.kind in {"npcc_html", "jiangsu_html"}:
        return HtmlEvidenceProbe(
            BoundedHTTP(client, allowed_hosts={spec.host}, max_bytes=1_000_000, delay_seconds=0.3),
            kind="npcc" if spec.kind == "npcc_html" else "jiangsu", max_items=max_items,
        )
    if spec.kind in {"pds_html", "biometric_html"}:
        kind = {"pds_html": "pds", "biometric_html": "biometric"}[spec.kind]
        return BoundedHtmlSourceAdapter(
            BoundedHTTP(client, allowed_hosts={spec.host}, max_bytes=1_000_000, delay_seconds=0.3),
            kind=kind, max_items=max_items,
        )
    raise ValueError("unknown_source_kind")


def ensure_source(session: Session, spec: SourceSpec, *, commit: bool = True) -> Source:
    source = session.scalar(select(Source).where(Source.slug == spec.slug))
    if source is not None:
        if source.allowed_hosts != [spec.host]:
            raise ValueError("source_host_policy_mismatch")
        if not spec.enabled and source.enabled:
            from .admin_models import AdminAudit
            source.enabled = False
            session.add(AdminAudit(actor="system", action="source.disable", subject=f"source:{source.id}",
                reason="2026-11-26负责人停用中国政府采购网：信息价值不足，停止采集，保留历史材料。",
                changes={"before": {"enabled": True}, "after": {"enabled": False}}))
            if commit:
                session.commit()
            else:
                session.flush()
        return source
    source = Source(slug=spec.slug, name=spec.name, region=spec.region,
                    country_code=spec.country_code, language=spec.language,
                    source_type=spec.source_type, topics=list(spec.topics),
                    allowed_hosts=[spec.host], enabled=spec.enabled,
                    tier=spec.tier,
                    participant_key=spec.host,
                    excerpt_allowed=False, full_text_allowed=False,
                    min_body_status="full_text")
    session.add(source)
    if commit:
        session.commit()
    else:
        session.flush()
    return source


def collect(session: Session, spec: SourceSpec, adapter: SourceAdapter) -> dict:
    source = ensure_source(session, spec)
    run = ingest(session, source, adapter)
    return source_funnel(session, run.id)


def main() -> None:
    parser = argparse.ArgumentParser(description="Bounded source preview, ingest, or explicit paid analysis")
    parser.add_argument("--source", choices=sorted(SOURCE_REGISTRY), required=True)
    parser.add_argument("--mode", choices=("preview", "ingest", "ingest-analyze"), default="preview")
    parser.add_argument("--max-items", type=int, default=2)
    parser.add_argument("--max-model-calls", type=int, default=2)
    parser.add_argument("--env", type=Path, default=DEFAULT_MODEL_ENV)
    parser.add_argument("--database-url", help="required for ingest; target database must already be migrated")
    parser.add_argument("--execute", action="store_true", help="required to enable public network requests")
    parser.add_argument("--allow-paid-model", action="store_true", help="required for ingest-analyze")
    args = parser.parse_args()
    if not args.execute:
        parser.error("pass --execute to enable bounded network requests")
    if not 1 <= args.max_items <= 5:
        parser.error("max-items must be between 1 and 5")
    if args.mode != "preview" and not args.database_url:
        parser.error("ingest requires an explicit --database-url")
    if args.mode == "ingest-analyze" and (not args.allow_paid_model or
                                          not 1 <= args.max_model_calls <= 5):
        parser.error("ingest-analyze requires --allow-paid-model and 1-5 max-model-calls")
    spec = SOURCE_REGISTRY[args.source]
    with httpx.Client(timeout=httpx.Timeout(35, connect=10), follow_redirects=False,
                      headers={"User-Agent": USER_AGENT}) as client:
        analyzer = None
        if args.mode == "ingest-analyze":
            base_url, api_key, model = load_local_credentials(args.env)
            if not model_listed(client, base_url, api_key, model):
                parser.error("configured model is not listed by the provider")
            analyzer = LiveAnalyzer(client, base_url, api_key, model)
        adapter = build_adapter(spec, client, max_items=args.max_items)
        if args.mode == "preview":
            candidates = adapter.candidates()
            result = {"source": spec.slug, "candidate_count": len(candidates),
                      "fetch_metrics": getattr(adapter, "diagnostics", {}),
                      "item_diagnostics": getattr(adapter, "item_diagnostics", []),
                      "body_status": {
                          "full_text": sum(bool(item.body) for item in candidates),
                          "abstract_only": sum(not item.body and bool(item.summary) for item in candidates),
                          "metadata_only": sum(not item.body and not item.summary for item in candidates),
                      }}
        else:
            engine = make_engine(args.database_url)
            try:
                with Session(engine) as session:
                    result = collect(session, spec, adapter)
                    if analyzer is not None:
                        result["processing"] = process_model_batch(
                            session, analyzer, max_calls=args.max_model_calls,
                            source_id=result["source_id"])
                        result = {**source_funnel(session, result["run_id"]),
                                  "processing": result["processing"]}
            finally:
                engine.dispose()
    print(json.dumps(result, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
