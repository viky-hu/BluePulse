from datetime import UTC, datetime

import pytest

from test_editions import db, report  # reuse realistic Article–Fact–Story fixtures
from bluepulse_backend.period_reports import compose_period, load_period, period_index, period_window


def test_iso_week_and_beijing_month_boundaries():
    assert period_window("weekly", "2026-W40")[0].isoformat() == "2026-09-27T16:00:00+00:00"
    assert period_window("monthly", "2026-11")[1].isoformat() == "2026-11-30T16:00:00+00:00"
    with pytest.raises(ValueError):
        period_window("weekly", "2026-W54")


def test_historical_period_uses_source_date_and_current_permissions(db, report):
    at = datetime(2026, 10, 8, 12, tzinfo=UTC)
    now = datetime(2026, 12, 10, 6, tzinfo=UTC)
    article, *_ = report(at)
    article.first_seen_at = now
    article.timeline_kind = "historical"
    db.commit()
    result = compose_period(db, "monthly", "2026-10", now=now)
    assert result["entries"] == 1
    view = load_period(db, "monthly", "2026-10", now)
    assert view["sections"][0]["items"][0]["itemId"] == article.id
    assert view["kind"] == "monthly" and view["prev"] is None
    article.source.excerpt_allowed = False
    db.commit()
    assert load_period(db, "monthly", "2026-10", now) is None
    assert period_index(db, "monthly", now) == []


def test_empty_and_unfinished_periods_do_not_publish_silent_shells(db):
    now = datetime(2026, 12, 10, 6, tzinfo=UTC)
    assert not compose_period(db, "monthly", "2026-10", now=now)["written"]
    with pytest.raises(ValueError, match="report_not_due"):
        compose_period(db, "monthly", "2026-12", now=now)


@pytest.mark.parametrize("copy,source", [
    ("拨款26.3万英镑", "Police awarded £263,000"),
    ("拨款26.3万英镑", "Police awarded £263K"),
    ("进行了50万次查询", "Police ran 500,000 searches"),
    ("进行了2亿次查询", "Police ran 200 million searches"),
    ("未声称已部署", "Police announced a trial"),
])
def test_grounded_numeric_equivalence_and_negative_stage(copy, source):
    from bluepulse_backend.editorial_copy import _validate_facts
    _validate_facts(copy, source)


def test_numeric_equivalence_does_not_allow_changed_amount():
    from bluepulse_backend.editorial_copy import _validate_facts
    with pytest.raises(ValueError):
        _validate_facts("拨款26.4万英镑", "Police awarded £263,000")


def test_historical_qualification_creates_fact_and_selects(db, report):
    from bluepulse_backend.grouping import apply_grouping, decide
    from bluepulse_backend.publication import selected
    at = datetime(2026, 10, 8, 12, tzinfo=UTC)
    now = datetime(2026, 12, 10, 6, tzinfo=UTC)
    article, *_ = report(at)
    article.timeline_kind = "historical"
    article.selected_at = None
    decision = decide(article, [], lambda *args: pytest.fail("No candidate requires no paid pair call"))
    assert decision.creates_fact and decision.adds_value
    apply_grouping(db, article, decision, now, {})
    assert selected(article, at=now)
    assert article.published_at == at and article.first_seen_at == at


def test_human_relevance_keeps_block_receipt_and_obtains_two_real_score_slots(monkeypatch):
    from bluepulse_backend import editorial
    from bluepulse_backend.models import Material, Source
    monkeypatch.setattr(editorial, "run_prefilter", lambda *a: {"label": "BLOCK", "reason": "old rejection"})
    monkeypatch.setattr(editorial, "_structure", lambda *a, **kw: ("single", {}, ("practice",), (), ()))
    monkeypatch.setattr(editorial, "_score", lambda step, data, n: (60 + n, str(n), None))
    article = Material(source_title="警方开展设备试点", source_body="警方开展设备试点，现场保留人工复核。",
                       body_status="full_text", source=Source(slug="test", selection_threshold=60))
    def writing(*args):
        return {"titleZh": "警方开展设备试点", "summaryZh": "警方开展设备试点，现场保留人工复核。"}, {}
    result = editorial.analyze(article, writing, relevance_override=True)
    assert result.label == "BLOCK" and result.prefilter["reason"] == "old rejection"
    assert result.scores == (61, 62) and result.summary
