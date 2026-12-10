"""Bounded, resumable recovery of actual assessments and report composition."""
import argparse
from datetime import date, timedelta
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from sqlalchemy import select
from sqlalchemy.orm import Session
from bluepulse_backend.cli import backup, initialize
from bluepulse_backend.admin_models import AdminAudit, AdminContentOverride
from bluepulse_backend.db import make_engine
from bluepulse_backend.editorial import preset_paths, SAFETY
from bluepulse_backend.editorial_copy import _validate_facts
from bluepulse_backend.edition_models import PeriodIssue
from bluepulse_backend.editorial_models import WorkItem
from bluepulse_backend.model_steps import Steps
from bluepulse_backend.models import Material, Source, now_utc
from bluepulse_backend.period_reports import compose_range
from bluepulse_backend.pipeline import Candidate, ingest
from bluepulse_backend.receipts import Budget
from bluepulse_backend.source_collection import SOURCE_REGISTRY, build_adapter
from bluepulse_backend.worker import Worker, _client, _daemon_lock, _schedule_material
from bluepulse_backend.work_queue import enqueue, serialized


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--seconds", type=int, default=600)
    args = parser.parse_args()
    if not args.execute:
        print("Plan: backup; restore qualified historical grouping; retry known copy failures; verify Nanjing original; compose reports. Max CNY 1.")
        return
    path = ROOT / "backend/data/demo-recovery-20261210.json"
    if path.exists():
        plan = json.loads(path.read_text(encoding="utf-8"))
    else:
        start = now_utc()
        plan = {"started_at": start.isoformat(), "ends_at": (start + timedelta(hours=2)).isoformat(),
                "run_key": "demo-recovery:" + start.isoformat()}
        path.write_text(json.dumps(plan), encoding="utf-8")
    os.environ.update(BLUEPULSE_TRIAL_STARTED_AT=plan["started_at"], BLUEPULSE_TRIAL_ENDS_AT=plan["ends_at"],
                      BLUEPULSE_TRIAL_DAILY_CNY="1", BLUEPULSE_TRIAL_TOTAL_CNY="1")
    deadline = time.monotonic() + min(max(args.seconds, 1), 900)
    with _daemon_lock() as lock:
        if lock is None:
            raise RuntimeError("stop_existing_worker_first")
        print(backup(), flush=True)
        initialize(local_live=True)
        engine = make_engine()
        key = plan["run_key"]
        budget = Budget(minute=60, hour=2000, day=5000, total=120)
        worker = Worker(engine, _client, budget=budget, run_key=key, translation_enabled=False)
        with serialized(engine) as session:
            failures = set(session.scalars(select(WorkItem.payload["material_id"].as_string()).where(
                WorkItem.status == "failed", WorkItem.error.in_(("invalid_editorial_copy", "provider_output_truncated")))))
            for item in session.scalars(select(Material).where(Material.withdrawn.is_(False))):
                source_day = item.published_date or (item.published_at.date() if item.published_at else None)
                if not source_day or source_day < date(2026, 10, 1):
                    continue
                kind = "analyze" if item.id in failures and item.editorial_revision != item.revision else (
                    "group" if item.public and item.featured_candidate and not item.selected_at else None)
                if kind:
                    job = enqueue(session, kind, f"demo-recovery-v1:{item.id}:{item.revision}",
                                  {"material_id": item.id, "revision": item.revision, "run_key": key}, now_utc())
                    if job.status == "pending":
                        item.grouping_status = "pending"
        # One verified official original, not a fabricated or relabelled WeChat source.
        url = "https://gaj.nanjing.gov.cn/jwdt/202611/t20261130_6051568.html"
        try:
            with _client() as client:
                adapter = build_adapter(SOURCE_REGISTRY["nanjing-police"], client, max_items=1)
                detail = adapter.fetch_detail(Candidate(url, "平安，南京城市活力的底气", language="zh"))
            class Details:
                def candidates(self):
                    return [detail]
            with Session(engine) as session:
                source = session.scalar(select(Source).where(Source.slug == "nanjing-police"))
                ingest(session, source, Details(), provenance={"mode": "operator_verified_original", "coverage": "partial"})
            with serialized(engine) as session:
                item = session.scalar(select(Material).where(Material.source_url == url))
                item.collection_state = "complete"
                # Reviewed original describes an actual command-to-drone dispatch workflow.
                # Retain the BLOCK receipt; human relevance does not prescribe either score.
                override = session.get(AdminContentOverride, item.id)
                if override is None:
                    override = AdminContentOverride(material_id=item.id, fields={"relevant": True})
                    session.add(override)
                    session.add(AdminAudit(actor="operator:demo-recovery", action="content.override",
                        subject=f"material:{item.id}", reason="原文明确记录安保智能体预警、指令调度无人机方舱、实时回传和联动处置，复核为直接警务科技应用；评分仍由模型独立完成。",
                        changes={"fields": ["relevant"], "sourceUrl": url}))
                if override.fields.get("relevant") is True and len((item.editorial_data or {}).get("scores", [])) != 2:
                    enqueue(session, "analyze", f"demo-manual-review-v1:{item.id}:{item.revision}",
                            {"material_id": item.id, "revision": item.revision, "run_key": key}, now_utc())
                else:
                    _schedule_material(session, item, now_utc(), run_key=key)
                    if item.grouping_status == "pending":
                        enqueue(session, "group", f"demo-manual-group-v1:{item.id}:{item.revision}",
                                {"material_id": item.id, "revision": item.revision, "run_key": key}, now_utc())
            print("Nanjing original verified and queued", flush=True)
        except Exception as exc:
            print("Nanjing verification: " + type(exc).__name__, flush=True)
        with serialized(engine) as session:
            for job in session.scalars(select(WorkItem).where(
                    WorkItem.payload["run_key"].as_string() == key, WorkItem.status == "pending")):
                job.due_at = now_utc()
        while time.monotonic() < deadline and worker.run_one(run_key=key, kinds={"analyze", "group"}):
            print("Processed one real editorial job", flush=True)
        with Session(engine) as session:
            print(json.dumps(compose_range(session, date(2026, 10, 1), now_utc().date(), execute=True,
                                           preview=True, refresh=True)), flush=True)
            identities = [(issue.kind, issue.key) for issue in session.scalars(select(PeriodIssue))]
        # Paid report overview, grounded only in the frozen real citations.
        for kind, label in identities:
            if time.monotonic() >= deadline:
                break
            with Session(engine) as session:
                issue = session.get(PeriodIssue, (kind, label))
                if issue.content.get("overview"):
                    continue
                articles = [{"title": r["title"], "summary": r["summary"]} for r in issue.content["items"]]
            source_text = "\n".join(r["title"] + "\n" + (r["summary"] or "") for r in articles)
            try:
                with _client() as client:
                    step = Steps(engine, client, preset_paths(), {}, f"period:{kind}:{label}", budget, key)
                    result, _ = step("understand", "period-overview", SAFETY +
                        "\n根据提供的真实报道写150至250字的警务科技刊物总述，概括具体技术与实战进展。"
                        "只陈述输入支持的事实，不新增人名、机构、项目、地点和数字，不写评测分数、系统运行或采集说明。"
                        "只输出JSON {overview:字符串}。", {"articles": articles}, 900)
                overview = result.get("overview")
                if not isinstance(overview, str) or not 40 <= len(overview) <= 600:
                    raise ValueError("invalid_overview")
                _validate_facts(overview, source_text)
                with Session(engine) as session:
                    issue = session.get(PeriodIssue, (kind, label))
                    issue.content = {**issue.content, "overview": overview,
                                     "overviewSubject": f"period:{kind}:{label}"}
                    session.commit()
                print(f"Model overview saved: {kind}/{label}", flush=True)
            except Exception as exc:
                print(f"Overview {kind}/{label}: {type(exc).__name__} {getattr(exc, 'code', str(exc))}", flush=True)
        with Session(engine) as session:
            jobs = session.scalars(select(WorkItem).where(WorkItem.payload["run_key"].as_string() == key)).all()
            plan["jobs"] = [{"kind": j.kind, "status": j.status, "error": j.error} for j in jobs]
        path.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
        engine.dispose()


if __name__ == "__main__":
    main()
