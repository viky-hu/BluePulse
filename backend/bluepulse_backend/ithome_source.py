"""IT Home's official AI/embodied channels, with explicit snapshot coverage."""
from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta, timezone
from html.parser import HTMLParser
import re
import time
from urllib.parse import urlsplit

from .live_sources import SourceFetchError, listing_evidence, parse_time
from .pipeline import Candidate
from .source_page import IncompleteArticle, SourcePageReader, bounded_details


HOST = "www.ithome.com"
CHANNEL_HOST = "next.ithome.com"
CHANNELS = {"ai": f"https://{CHANNEL_HOST}/ai", "embodied": f"https://{CHANNEL_HOST}/ei"}
ARTICLE_PATH = re.compile(r"/(?:0|[1-9][0-9]?)/[0-9]{3}/[0-9]{3}\.htm")
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "wbr"}
TEXT_TAGS = {"p", "li", "h2", "h3", "h4", "blockquote", "pre", "tr"}
SKIP_TAGS = {"script", "style", "noscript", "nav", "aside", "footer", "form"}
SKIP_CLASSES = {"ad-tips", "ad_tips", "related_post", "shareto", "down_app", "newsgrade"}


def article_url(url):
    try:
        parts = urlsplit(url)
        return (parts.scheme == "https" and parts.netloc == HOST and not parts.query and not parts.fragment
                and bool(ARTICLE_PATH.fullmatch(parts.path)))
    except (TypeError, ValueError):
        return False


class _HTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []

    def inside(self, *, tag=None, css=None, id=None):
        return any((tag is None or name == tag) and (css is None or css in attrs.get("class", "").split())
                   and (id is None or attrs.get("id") == id) for name, attrs in self.stack)

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag not in VOID:
            self.stack.append((tag, values))
        self.start(tag, values)

    def handle_endtag(self, tag):
        index = next((i for i in range(len(self.stack) - 1, -1, -1) if self.stack[i][0] == tag), None)
        if index is not None:
            self.end(tag, self.stack[index:])
            del self.stack[index:]

    def start(self, tag, attrs):
        pass

    def end(self, tag, closing):
        pass


class ChannelHTML(_HTML):
    def __init__(self):
        super().__init__()
        self.rows, self.current = [], None

    def start(self, tag, attrs):
        if tag == "div" and "c" in attrs.get("class", "").split() and self.inside(id="list") and self.inside(css="bl"):
            self.current = {"url": "", "title": "", "summary": "", "published_at": parse_time(attrs.get("data-ot"))}
            if self.current["published_at"]:
                self.current["published_at"] = self.current["published_at"].replace(microsecond=0)
        if self.current is not None and tag == "a" and "title" in attrs.get("class", "").split():
            self.current["url"] = attrs.get("href", "")

    def handle_data(self, data):
        if self.current is not None:
            if self.inside(tag="a", css="title"):
                self.current["title"] += data
            elif self.inside(css="m"):
                self.current["summary"] += data

    def end(self, tag, closing):
        if self.current is not None and any("c" in attrs.get("class", "").split() for _, attrs in closing):
            self.rows.append(self.current)
            self.current = None


class ArticleHTML(_HTML):
    def __init__(self):
        super().__init__()
        self.title, self.date, self.body, self.author = [], [], [], []
        self.description = None
        self.closed_body = False

    def skipped(self):
        return any(tag in SKIP_TAGS or set(attrs.get("class", "").split()) & SKIP_CLASSES
                   for tag, attrs in self.stack)

    def in_body(self):
        return self.inside(css="post_content", id="paragraph") and not self.skipped()

    def start(self, tag, attrs):
        if tag == "meta" and attrs.get("name") == "description":
            self.description = attrs.get("content")
        if self.in_body() and tag in TEXT_TAGS | {"br"}:
            self.body.append("\n")

    def handle_data(self, data):
        if self.skipped():
            return
        if self.inside(tag="h1") and not self.inside(css="related_post"):
            self.title.append(data)
        if self.inside(id="pubtime_baidu"):
            self.date.append(data)
        if self.inside(id="author_baidu") and self.inside(tag="strong"):
            self.author.append(data)
        if self.in_body():
            self.body.append(data)

    def end(self, tag, closing):
        if self.in_body() and tag in TEXT_TAGS:
            self.body.append("\n")
        if any(attrs.get("id") == "paragraph" and "post_content" in attrs.get("class", "").split()
               for _, attrs in closing):
            self.closed_body = True


class IthomeChannelsAdapter:
    listing_entries = CHANNELS

    def __init__(self, http, *, max_items=2, sleeper=time.sleep):
        if not 1 <= max_items <= 5 or http.allowed_hosts != {HOST, CHANNEL_HOST}:
            raise ValueError("invalid_ithome_configuration")
        self.http, self.max_items = http, max_items
        self.channel_reader = SourcePageReader(http, CHANNELS["ai"], sleeper)
        self.article_reader = SourcePageReader(http, f"https://{HOST}/", sleeper)
        self.diagnostics, self.item_diagnostics = {}, []

    def iter_entry_pages(self, entry, *, start=0):
        if entry not in CHANNELS or start != 0:
            raise SourceFetchError("invalid_listing_offset")
        self.channel_reader.refresh()
        parser = ChannelHTML()
        parser.feed(self.channel_reader.get(CHANNELS[entry], "text/html").decode("utf-8-sig", "replace"))
        if not parser.rows:
            raise SourceFetchError("listing_records_missing")
        items, seen = [], set()
        for row in parser.rows:
            if not article_url(row["url"]) or row["url"] in seen or not row["title"].strip():
                continue
            seen.add(row["url"])
            items.append(Candidate(url=row["url"], title=" ".join(row["title"].split())[:500],
                                   summary=" ".join(row["summary"].split())[:1000] or None,
                                   published_at=row["published_at"], language="zh-CN"))
        if not items:
            raise SourceFetchError("listing_no_article_links")
        # The site's Load More URL has a query, explicitly disallowed by robots.
        # Never turn a finite channel snapshot into an exhausted/full archive.
        self.listing_page_evidence = listing_evidence(
            (row["published_at"] for row in parser.rows), ordered=True, terminal="truncated")
        self.diagnostics.setdefault("channels", {})[entry] = {"raw_cards": len(parser.rows), "candidates": len(items)}
        self.diagnostics.update(channel=entry, channel_items=len(items), pagination="robots_disallowed_query_endpoint")
        yield items, None

    def list_candidates(self, *, first_import=False):
        rows, seen = [], set()
        pages = [next(self.iter_entry_pages(entry))[0] for entry in CHANNELS]
        # Diagnostic preview samples both channels before taking the caller's cap.
        for index in range(max(map(len, pages), default=0)):
            for page in pages:
                if index < len(page) and page[index].url not in seen:
                    rows.append(page[index])
                    seen.add(page[index].url)
        return rows

    def fetch_detail(self, candidate):
        if not article_url(candidate.url):
            raise SourceFetchError("invalid_article_url")
        self.article_reader.refresh()
        self.diagnostics["detail_attempts"] = self.diagnostics.get("detail_attempts", 0) + 1
        parser = ArticleHTML()
        parser.feed(self.article_reader.get(candidate.url, "text/html").decode("utf-8-sig", "replace"))
        body = "\n".join(" ".join(line.split()) for line in "".join(parser.body).splitlines() if line.strip())
        title = " ".join("".join(parser.title).split())[:500]
        try:
            published = datetime.strptime("".join(parser.date).strip(), "%Y/%m/%d %H:%M:%S").replace(
                tzinfo=timezone(timedelta(hours=8))).astimezone(UTC)
        except ValueError as exc:
            raise SourceFetchError("detail_date_unverified") from exc
        if not title or len(body) < 120 or not parser.closed_body or len(body) > 100_000:
            raise IncompleteArticle(len(body))
        self.diagnostics["detail_full_text"] = self.diagnostics.get("detail_full_text", 0) + 1
        return replace(candidate, title=title, body=body, summary=parser.description or candidate.summary,
                       published_at=published, published_date=published.astimezone(timezone(timedelta(hours=8))).date(),
                       language="zh-CN", author="".join(parser.author).strip() or None)

    def candidates(self):
        self.diagnostics, self.item_diagnostics = {"detail_failed": 0}, []
        return bounded_details(self.list_candidates()[:self.max_items], self.fetch_detail,
                               self.diagnostics, self.item_diagnostics)
