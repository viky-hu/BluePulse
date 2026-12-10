"""Source-date weekly/monthly compilations of genuinely reviewed public materials.

No new model judgement is invented: citations retain their article revision and
are projected through the current public permission boundary on every read.
"""
from collections import defaultdict
from datetime import UTC, date, datetime, time, timedelta
import re

from sqlalchemy import select
from sqlalchemy.orm import joinedload

from .daily_inputs import BEIJING
from .daily_reports import SECTIONS, _citation, _current_materials, _public_citation, _available
from .edition_evidence import public_at, timeline_at, utc
from .edition_models import PeriodIssue
from .models import Material, now_utc


def period_key(kind, day):
    if kind == "weekly":
        year, week, _ = day.isocalendar()
        return f"{year:04d}-W{week:02d}"
    if kind == "monthly":
        return day.strftime("%Y-%m")
    raise ValueError("invalid_report_kind")


def period_window(kind, key):
    if kind == "weekly" and re.fullmatch(r"\d{4}-W\d{2}", key):
        start = date.fromisocalendar(int(key[:4]), int(key[6:]), 1)
        end = start + timedelta(days=7)
    elif kind == "monthly" and re.fullmatch(r"\d{4}-\d{2}", key):
        start = date.fromisoformat(key + "-01")
        end = date(start.year + (start.month == 12), start.month % 12 + 1, 1)
    else:
        raise ValueError("invalid_report_key")
    return tuple(datetime.combine(day, time.min, BEIJING).astimezone(UTC) for day in (start, end))


def compose_period(session, kind, key, *, now=None, preview=False, refresh=False):
    now = utc(now or now_utc())
    start, end = period_window(kind, key)
    if start > now or end > now and not preview:
        raise ValueError("report_not_due")
    issue = session.get(PeriodIssue, (kind, key))
    if issue and not refresh:
        return {"kind": kind, "key": key, "entries": len(issue.content["items"]), "written": False}
    rows = session.scalars(select(Material).options(joinedload(Material.source)).where(
        Material.public.is_(True), Material.editorial_revision == Material.revision,
        Material.first_seen_at <= now)).all()
    eligible = []
    for article in rows:
        if not public_at(article, now) or not article.relevant:
            continue
        # Unknown source dates cannot be assigned to a historical period by discovery time.
        if article.published_at:
            at = utc(article.published_at)
        elif article.published_date and article.timeline_kind != "unknown":
            at = datetime.combine(article.published_date, time.min, BEIJING).astimezone(UTC)
        else:
            continue
        if start <= at < min(end, now):
            eligible.append(article)
    eligible.sort(key=lambda a: (-(a.importance_score or 0), -timeline_at(a).timestamp(), a.id))
    if not eligible:
        return {"kind": kind, "key": key, "entries": 0, "written": False}
    content = {"items": [_citation(a, None, {a.id: a.revision}) for a in eligible],
               "generator": {"version": "period-source-date-v1", "mode": "reviewed-material-compilation",
                             "preview": end > now, "windowStart": start.isoformat(), "windowEnd": end.isoformat()}}
    if issue and issue.content["items"] == content["items"]:
        for field in ("overview", "overviewSubject"):
            if field in issue.content:
                content[field] = issue.content[field]
    if issue is None:
        session.add(PeriodIssue(kind=kind, key=key, generated_at=now, content=content))
    elif issue.content != content:
        issue.content, issue.generated_at = content, now
    session.commit()
    return {"kind": kind, "key": key, "entries": len(eligible), "written": True}


def period_index(session, kind, now=None):
    now = utc(now or now_utc())
    issues = list(session.scalars(select(PeriodIssue).where(
        PeriodIssue.kind == kind, PeriodIssue.generated_at <= now).order_by(PeriodIssue.key.desc())))
    current = _current_materials(session, {r["itemId"] for issue in issues for r in issue.content["items"]})
    result = []
    for issue in reversed(issues):
        count = sum(_available(r, current, now) is not None for r in issue.content["items"])
        if count:
            result.append({"key": issue.key, "issueNumber": len(result) + 1,
                           "title": _title(kind, issue), "count": count})
    return list(reversed(result))


def _title(kind, issue):
    label = "周报" if kind == "weekly" else "月报"
    suffix = " · 本期持续更新" if issue.content["generator"]["preview"] else ""
    return f"警务科技{label} · {issue.key}{suffix}"


def load_period(session, kind, key, now=None):
    now = utc(now or now_utc())
    issue = session.get(PeriodIssue, (kind, key))
    index = period_index(session, kind, now)
    position = next((n for n, entry in enumerate(index) if entry["key"] == key), None)
    if issue is None or position is None:
        return None
    current = _current_materials(session, {r["itemId"] for r in issue.content["items"]})
    raw = [r for r in issue.content["items"] if _available(r, current, now)]
    citations = [_public_citation(r, current, now) for r in raw]
    sections = defaultdict(list)
    for r, c in zip(raw, citations):
        sections[SECTIONS.get(r["category"], "其他警务科技")].append(c)
    overview = (f"本期收录 {len(citations)} 篇警务科技报道，覆盖 "
                + "、".join(sections) + "。" + "围绕技术进展与实战应用，梳理值得关注的变化。")
    if len(raw) == len(issue.content["items"]) and all(
            current[r["itemId"]].zh_summary == r["summary"] for r in raw):
        overview = issue.content.get("overview") or overview
    return {"kind": kind, "key": key, "issueNumber": index[position]["issueNumber"],
            "title": _title(kind, issue), "generatedAt": utc(issue.generated_at).isoformat(),
            "lead": {"title": citations[0]["title"], "leadParagraph": citations[0]["summary"] or ""},
            "leadItemId": citations[0]["itemId"], "overview": overview, "highlights": citations[:3],
            "sections": [{"label": label, "summary": None, "items": items} for label, items in sections.items()],
            "flashes": [], "cover": None,
            "metrics": {"reports": len(citations), "sources": len({current[r['itemId']].source_id for r in raw})},
            "readingMinutes": max(1, sum(len(c["title"]) + len(c["summary"] or "") for c in citations) // 350),
            "prev": index[position + 1]["key"] if position + 1 < len(index) else None,
            "next": index[position - 1]["key"] if position else None}


def compose_range(session, start, through, *, execute=False, preview=False, refresh=False):
    if start > through:
        raise ValueError("invalid_report_range")
    now = utc(now_utc())
    keys = {kind: set() for kind in ("weekly", "monthly")}
    day = start
    while day <= through:
        for kind in keys:
            keys[kind].add(period_key(kind, day))
        day += timedelta(days=1)
    results = []
    for kind, labels in keys.items():
        for key in sorted(labels):
            a, b = period_window(kind, key)
            if a > now or b > now and not preview:
                continue
            results.append(compose_period(session, kind, key, now=now, preview=preview, refresh=refresh)
                           if execute else {"kind": kind, "key": key, "execute": False})
    return results


def compose_due_periods(session, now=None):
    now = utc(now or now_utc())
    local = now.astimezone(BEIJING).date()
    result = []
    for kind in ("weekly", "monthly"):
        current = period_key(kind, local)
        start, _ = period_window(kind, current)
        if now < start + timedelta(hours=10, minutes=30 if kind == "monthly" else 0):
            continue
        previous_day = start.astimezone(BEIJING).date() - timedelta(days=1)
        result.append(compose_period(session, kind, period_key(kind, previous_day), now=now, refresh=True))
    return result
