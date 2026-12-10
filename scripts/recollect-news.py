"""Operator-driven date-window recollection using Pulse's production adapters.

No network/database mutation without --execute. No permanent cursor reset,
automatic source scheduling, forced editorial approval, or translation.
"""
import argparse
from collections import Counter
from datetime import UTC, date, datetime, time, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import time as timer
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from sqlalchemy import select
from sqlalchemy.orm import Session
from bluepulse_backend.collection_version import collection_identity
from bluepulse_backend.db import database_url, make_engine
from bluepulse_backend.editorial_models import PaidAttempt, PaidReceipt, WorkItem
from bluepulse_backend.live_model import load_local_credentials
from bluepulse_backend.models import Discovery, Material, Source, now_utc
from bluepulse_backend.pipeline import ingest
from bluepulse_backend.publication import selected, visible
from bluepulse_backend.receipts import Budget
from bluepulse_backend.source_collection import SOURCE_REGISTRY, build_adapter, source_listing_entries
from bluepulse_backend.trial_report import summary
from bluepulse_backend.worker import Worker, _client, _daemon_lock, _schedule_material
from bluepulse_backend.work_queue import serialized, utc

BEIJING = timezone(timedelta(hours=8))


def write_json(path, data):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    temporary.replace(path)


def disposition(candidate, start, through, at):
    if candidate.published_at:
        stamp = utc(candidate.published_at)
        return "in_window" if start <= stamp <= at and stamp.astimezone(BEIJING).date() <= through else "outside_window"
    if candidate.published_date:
        return "in_window_date_only" if start.astimezone(BEIJING).date() <= candidate.published_date <= min(through, at.astimezone(BEIJING).date()) else "outside_window"
    return "date_unverified"


def attach_capture(adapter, capture):
    http = getattr(adapter, "http", None)
    if http is None:
        http = getattr(getattr(adapter, "reader", None), "http", None)
    if http is None:
        raise ValueError("adapter_evidence_transport_missing")
    http.on_body = capture


def scan(spec, output, start, through, deadline, page_limit):
    """Fetch through the existing adapters; retain errors and bounded coverage."""
    result = {"source": spec.slug, "entries": {}, "items": [], "errors": []}
    details, seen = [], set()
    raw_dir = output / "raw"
    raw_dir.mkdir(exist_ok=True)

    def capture(url, raw):
        digest = hashlib.sha256(raw).hexdigest()
        name = f"{spec.slug}-{digest}.raw"
        (raw_dir / name).write_bytes(raw)
        with (output / "pages.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps({"url": url, "sha256": digest, "file": "raw/" + name,
                                     "source": spec.slug, "status": 200, "captured_at": now_utc().isoformat()}) + "\n")

    with _client() as client:
        adapter = build_adapter(spec, client, max_items=2)
        attach_capture(adapter, capture)
        for entry in source_listing_entries(spec):
            coverage = {"status": "partial", "reason": "not_started", "pages": 0}
            result["entries"][entry] = coverage
            if now_utc() >= deadline:
                coverage["reason"] = "run_deadline"
                continue
            try:
                named = getattr(adapter, "iter_entry_pages", None)
                pages = named(entry, start=0) if named else adapter.iter_listing_pages(start=0)
                for index, (items, following) in enumerate(pages):
                    coverage["pages"] += 1
                    proof = dict(getattr(adapter, "listing_page_evidence", {}) or {})
                    coverage["proof"] = proof
                    for candidate in items:
                        if now_utc() >= deadline:
                            raise TimeoutError("run_deadline")
                        if candidate.url in seen:
                            continue
                        seen.add(candidate.url)
                        status = disposition(candidate, start, through, now_utc())
                        if status == "outside_window":
                            continue
                        # Unknown list dates need the real detail, not an invented timestamp.
                        try:
                            detail = adapter.fetch_detail(candidate)
                            status = disposition(detail, start, through, now_utc())
                            item = {"url": candidate.url, "entry": entry, "status": status,
                                    "title": detail.title, "published_at": detail.published_at,
                                    "published_date": detail.published_date, "captured_at": now_utc()}
                            if status.startswith("in_window") and detail.body:
                                details.append(detail)
                            elif status.startswith("in_window"):
                                item["status"] = "detail_incomplete"
                            result["items"].append(item)
                        except Exception as exc:
                            result["items"].append({"url": candidate.url, "entry": entry,
                                                    "status": "detail_failed", "error": getattr(exc, "code", type(exc).__name__)})
                    # A complete old raw page proves the boundary; never rely on filtered candidates.
                    newest = proof.get("newest_at")
                    newest_day = (utc(newest).astimezone(BEIJING).date() if isinstance(newest, datetime)
                                  else date.fromisoformat(str(newest)[:10]) if newest else None)
                    if proof.get("ordered") and newest_day and newest_day < start.astimezone(BEIJING).date():
                        coverage.update(status="complete", reason="publication_window")
                        break
                    if following is None:
                        complete = proof.get("terminal") == "exhausted" and not proof.get("undated")
                        coverage.update(status="complete" if complete else "partial",
                                        reason="archive_exhausted" if complete else "coverage_unproven_or_truncated")
                        break
                    if index + 1 >= page_limit:
                        coverage["reason"] = "operator_page_limit"
                        break
            except Exception as exc:
                coverage.update(status="failed", reason=getattr(exc, "code", str(exc) if isinstance(exc, TimeoutError) else type(exc).__name__))
                result["errors"].append({"entry": entry, "error": coverage["reason"]})
    return details, result


class VerifiedDetails:
    """Production ingest input containing only actual source-verified articles."""
    def __init__(self, details):
        self.details = details

    def candidates(self):
        return self.details


def apply(engine, spec, details, report, run_key):
    with Session(engine) as session:
        source = session.scalar(select(Source).where(Source.slug == spec.slug))
        if source is None or not source.enabled:
            return {"skipped": "source_not_enabled_in_database"}
        run = ingest(session, source, VerifiedDetails(details), provenance=json.loads(json.dumps({
            **collection_identity(), "mode": "operator_window_recollect", "window": report["window"],
            "entries": report["entries"], "coverage": "complete" if all(
                entry["status"] == "complete" for entry in report["entries"].values()) else "partial"}, default=str)))
        ids = list(session.scalars(select(Discovery.material_id).where(Discovery.run_id == run.id,
                                                                      Discovery.material_id.is_not(None))))
        source_id, run_id = source.id, run.id
    with serialized(engine) as session:
        for item in session.scalars(select(Material).where(Material.id.in_(ids))):
            if item.source_id == source_id and item.source_body:
                item.collection_state = "complete"
                _schedule_material(session, item, now_utc(), run_key=run_key)
    return {"run_id": run_id, "material_ids": ids}


def process_jobs(engine, worker, plan, output, deadline):
    checkpoint = timer.monotonic()
    while now_utc() < deadline:
        worked = worker.run_one(run_key=plan["run_key"], kinds={"analyze", "group"})
        if timer.monotonic() - checkpoint >= 30:
            write_json(output / "cost-and-queue.json", summary())
            print("Processing editorial queue; cost-and-queue.json updated.", flush=True)
            checkpoint = timer.monotonic()
        if worked:
            continue
        with Session(engine) as session:
            pending = list(session.scalars(select(WorkItem).where(
                WorkItem.payload["run_key"].as_string() == plan["run_key"],
                WorkItem.kind.in_(("analyze", "group")), WorkItem.status.in_(("pending", "running")))))
            if not pending or any(job.error in {"trial_daily_cny", "trial_total_cny", "trial_unpriced_model",
                                               "trial_unpriced_attempt", "trial_outside_window"} for job in pending):
                break
        timer.sleep(2)


def annotate(engine, output, plan):
    """Per-original-URL dispositions, including actual attempts and release state."""
    with Session(engine) as session:
        for slug in plan["finished_sources"]:
            path = output / (slug + ".json")
            report = json.loads(path.read_text(encoding="utf-8"))
            counts = Counter()
            for row in report["items"]:
                material = session.scalar(select(Material).where(Material.canonical_url == row["url"]))
                if material:
                    editorial = material.editorial_data or {}
                    attempts = list(session.execute(select(PaidAttempt.status, PaidReceipt.purpose).join(
                        PaidReceipt, PaidAttempt.receipt_key == PaidReceipt.key).where(
                            PaidAttempt.sent_at >= datetime.fromisoformat(plan["started_at"]),
                            PaidReceipt.subject == f"article:{material.id}:{material.revision}")))
                    row["assessment"] = {"material_id": material.id, "revision": material.revision,
                                         "label": editorial.get("label"), "reason": editorial.get("prefilter"),
                                         "current_revision_judged": material.editorial_revision == material.revision,
                                         "public": visible(material), "selected": selected(material),
                                         "actual_model_attempts": [{"status": status, "purpose": purpose} for status, purpose in attempts]}
                    if row["status"].startswith("in_window"):
                        counts[editorial.get("label") or "UNJUDGED"] += 1
                        counts["PUBLIC"] += int(visible(material))
                        counts["SELECTED"] += int(selected(material))
            report["counts"] = dict(counts)
            write_json(path, report)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-date", type=date.fromisoformat, default=date(2026, 12, 1))
    parser.add_argument("--through-date", type=date.fromisoformat, default=date(2026, 12, 10))
    parser.add_argument("--output", type=Path, default=ROOT / "backend/data/recollect-20261201-20261210")
    parser.add_argument("--max-hours", type=int, choices=range(1, 25), default=6)
    parser.add_argument("--max-pages", type=int, choices=range(1, 101), default=20)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args(argv)
    if args.from_date > args.through_date:
        parser.error("from-date must not exceed through-date")
    specs = [spec for spec in SOURCE_REGISTRY.values() if spec.enabled]
    print(json.dumps({"from": str(args.from_date), "through": str(args.through_date), "sources": [s.slug for s in specs],
                      "budget_cny": 10, "translation": False, "execute": args.execute}, ensure_ascii=False))
    if not args.execute:
        return
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    manifest = output / "run.json"
    start = datetime.combine(args.from_date, time.min, BEIJING).astimezone(UTC)
    if manifest.exists():
        plan = json.loads(manifest.read_text(encoding="utf-8"))
        if plan["from"] != str(args.from_date) or plan["through"] != str(args.through_date) or plan["database"] != database_url():
            parser.error("existing run must retain its window and database")
    else:
        now = now_utc()
        plan = {"from": str(args.from_date), "through": str(args.through_date), "database": database_url(),
                "started_at": now.isoformat(), "ends_at": (now + timedelta(hours=args.max_hours)).isoformat(),
                "run_key": "recollect:" + now.isoformat(), "finished_sources": [], "identity": collection_identity()}
    deadline = datetime.fromisoformat(plan["ends_at"])
    if now_utc() >= deadline or plan["identity"] != collection_identity():
        parser.error("run expired or collector changed; do not silently reset its budget")
    base, _, model = load_local_credentials()
    if urlsplit(base).hostname != "api.deepseek.com" or model != "deepseek-flash":
        parser.error("this monetary guard requires official deepseek-flash")
    os.environ.update(BLUEPULSE_TRIAL_STARTED_AT=plan["started_at"], BLUEPULSE_TRIAL_ENDS_AT=plan["ends_at"],
                      BLUEPULSE_TRIAL_DAILY_CNY="10", BLUEPULSE_TRIAL_TOTAL_CNY="10", BLUEPULSE_TRANSLATION_ENABLED="0")
    with _daemon_lock() as handle:
        if handle is None:
            parser.error("stop the existing Worker before executing")
        write_json(manifest, plan)
        engine = make_engine()
        worker = Worker(engine, _client, budget=Budget(10, 100, 1000), collect_enabled=False,
                        run_key=plan["run_key"], translation_enabled=False)
        try:
            for spec in specs:
                if spec.slug in plan["finished_sources"] or now_utc() >= deadline:
                    continue
                with Session(engine) as session:
                    configured = session.scalar(select(Source).where(Source.slug == spec.slug))
                    enabled = bool(configured and configured.enabled)
                if not enabled:
                    write_json(output / (spec.slug + ".json"), {"source": spec.slug, "items": [],
                               "entries": {"source": {"status": "skipped", "reason": "source_not_enabled_in_database"}}})
                    plan["finished_sources"].append(spec.slug)
                    write_json(manifest, plan)
                    continue
                print("Collecting " + spec.slug, flush=True)
                details, report = scan(spec, output, start, args.through_date, deadline, args.max_pages)
                report["window"] = {"from": start, "through": min(now_utc(), datetime.combine(args.through_date + timedelta(days=1), time.min, BEIJING))}
                report["ingest"] = apply(engine, spec, details, report, plan["run_key"])
                write_json(output / (spec.slug + ".json"), report)
                plan["finished_sources"].append(spec.slug)
                write_json(manifest, plan)
            process_jobs(engine, worker, plan, output, deadline)
            with Session(engine) as session:
                jobs = list(session.scalars(select(WorkItem).where(
                    WorkItem.payload["run_key"].as_string() == plan["run_key"], WorkItem.kind.in_(("analyze", "group")))))
                plan["jobs"] = dict(Counter(job.status for job in jobs))
                plan["pending_or_failed"] = [{"kind": j.kind, "status": j.status, "error": j.error, "due_at": j.due_at}
                                             for j in jobs if j.status != "done"]
            incomplete = any(any(e["status"] != "complete" for e in json.loads(
                (output / (slug + ".json")).read_text(encoding="utf-8"))["entries"].values()) for slug in plan["finished_sources"])
            plan["status"] = "needs_review" if incomplete or plan["pending_or_failed"] or len(plan["finished_sources"]) != len(specs) else "processed"
        finally:
            annotate(engine, output, plan)
            write_json(manifest, plan)
            write_json(output / "cost-and-queue.json", summary())
            engine.dispose()
    print("Saved reports to " + str(output))


if __name__ == "__main__":
    main()
