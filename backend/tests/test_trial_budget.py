from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Event

import httpx
import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from bluepulse_backend.db import Base, make_engine
from bluepulse_backend.editorial_models import PaidAttempt
from bluepulse_backend.receipts import Budget, BudgetWait, PaidGateway, ReceiptUnknown
from bluepulse_backend.trial_budget import configuration, request_bound


NOW = datetime(2026, 12, 1, 12, tzinfo=UTC)


def setup_trial(tmp_path, monkeypatch):
    for key, value in {"STARTED_AT": NOW.isoformat(), "ENDS_AT": (NOW + timedelta(hours=72)).isoformat(),
                       "DAILY_CNY": "0.03", "TOTAL_CNY": "0.05"}.items():
        monkeypatch.setenv("BLUEPULSE_TRIAL_" + key, value)
    engine = make_engine(f"sqlite:///{tmp_path / 'trial.db'}")
    Base.metadata.create_all(engine)
    return engine


def gateway(engine, clock=lambda: NOW, service="api.deepseek.com"):
    return PaidGateway(engine, service=service, budget=Budget(100, 1000, 1000), clock=clock)


def test_money_is_reserved_before_concurrent_send_and_survives_restart(tmp_path, monkeypatch):
    engine = setup_trial(tmp_path, monkeypatch)
    entered, release = Event(), Event()

    def send():
        entered.set()
        assert release.wait(5)
        return httpx.Response(200, json={"choices": []})  # No usage: retain reservation.

    bound = {"reserved_cny": "0.02"}
    with ThreadPoolExecutor(max_workers=1) as pool:
        first = pool.submit(gateway(engine).request, "a", "first", {}, send, cost_bound=bound)
        try:
            assert entered.wait(5)
            with pytest.raises(BudgetWait, match="trial_daily_cny"):
                gateway(engine).request("b", "second", {}, lambda: pytest.fail("overspent"), cost_bound=bound)
        finally:
            release.set()
        first.result()
    with pytest.raises(BudgetWait, match="trial_daily_cny"):
        gateway(engine).request("b", "second", {}, lambda: pytest.fail("restart reset budget"), cost_bound=bound)
    # Replaying an already stored response consumes no further money.
    gateway(engine).request("a", "first", {}, lambda: pytest.fail("duplicate paid call"), cost_bound=bound)
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(PaidAttempt)) == 1


def test_usage_releases_unused_reservation_but_total_cap_persists_across_days(tmp_path, monkeypatch):
    engine = setup_trial(tmp_path, monkeypatch)
    bound = {"reserved_cny": "0.025"}
    send = lambda: httpx.Response(200, json={"usage": {"prompt_tokens": 1000, "completion_tokens": 2000}})
    # Each costs .018 at peak; two cannot fit a .03 rolling-day budget.
    gateway(engine).request("a", "one", {}, send, cost_bound=bound)
    with pytest.raises(BudgetWait, match="trial_daily_cny"):
        gateway(engine).request("a", "two", {}, send, cost_bound=bound)
    gateway(engine, lambda: NOW + timedelta(hours=25)).request("a", "two", {}, send, cost_bound=bound)
    with pytest.raises(BudgetWait, match="trial_total_cny"):
        gateway(engine, lambda: NOW + timedelta(hours=50)).request("a", "three", {}, send, cost_bound=bound)


def test_unknown_response_keeps_reservation_and_unpriced_provider_is_blocked(tmp_path, monkeypatch):
    engine = setup_trial(tmp_path, monkeypatch)

    def send():
        raise httpx.ReadTimeout("unknown billing")

    with pytest.raises(ReceiptUnknown):
        gateway(engine).request("a", "one", {}, send, cost_bound={"reserved_cny": "0.02"})
    with pytest.raises(BudgetWait, match="trial_daily_cny"):
        gateway(engine, lambda: NOW + timedelta(hours=25)).request("b", "two", {}, send, cost_bound={"reserved_cny": "0.02"})
    with pytest.raises(BudgetWait, match="trial_unpriced_model"):
        gateway(engine, service="other.example").request("c", "three", {}, send)


def test_trial_deadline_and_incomplete_configuration_fail_closed(tmp_path, monkeypatch):
    engine = setup_trial(tmp_path, monkeypatch)
    with pytest.raises(BudgetWait, match="trial_outside_window"):
        gateway(engine, lambda: NOW + timedelta(hours=72)).request("a", "one", {}, lambda: pytest.fail("expired"))
    monkeypatch.delenv("BLUEPULSE_TRIAL_ENDS_AT")
    with pytest.raises(ValueError, match="trial_budget_incomplete"):
        configuration()


def test_request_bound_requires_priced_flash_non_thinking_and_bounded_output():
    payload = {"model": "deepseek-flash", "thinking": {"type": "disabled"}, "max_tokens": 2048,
               "messages": [{"role": "user", "content": "警务科技"}]}
    assert request_bound(payload)["input_token_bound"] > 2048
    assert request_bound({**payload, "model": "deepseek-v4-pro"}) is None
    assert request_bound({**payload, "thinking": {"type": "enabled"}}) is None


def test_real_steps_use_the_money_gateway_and_summary_reads_saved_usage(tmp_path, monkeypatch):
    import json
    from bluepulse_backend.model_steps import Steps
    from bluepulse_backend.trial_report import summary

    engine = setup_trial(tmp_path, monkeypatch)
    monkeypatch.setenv("BLUEPULSE_DATABASE_URL", str(engine.url))
    credentials = tmp_path / "model.env"
    credentials.write_text("base_url=https://api.deepseek.com\nkey=fixture\nllm_id=deepseek-flash\n")
    sent = []

    def send(request):
        sent.append(json.loads(request.content))
        return httpx.Response(200, json={"usage": {"prompt_tokens": 10, "completion_tokens": 5},
                                        "choices": [{"finish_reason": "stop", "message": {"content": '{"ok": true}'}}]})

    with httpx.Client(transport=httpx.MockTransport(send)) as client:
        steps = Steps(engine, client, {"default": credentials}, {}, "fixture", Budget(10, 10, 10), clock=lambda: NOW)
        assert steps("prefilter", "one", "Source evidence", {"text": "Example"}, 100)[0] == {"ok": True}
    report = summary()
    assert report["attempts"] == 1 and report["unpriced_attempts"] == 0
    assert report["protected_cny"] == "0.00006"
    assert sent[0]["thinking"] == {"type": "disabled"}
