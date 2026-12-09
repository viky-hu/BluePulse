"""Conservative, transactionally reserved CNY limits for a bounded local trial.

DeepSeek Flash official RMB rates checked 2026-12-01. Admission always uses
peak, uncached pricing, including outstanding/unknown requests. Provider bills
and calls made outside this database remain separate from this local guard.
"""
from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal
import json
import os

from sqlalchemy import select

from .editorial_models import PaidAttempt
from .work_queue import utc


def configuration():
    names = ("STARTED_AT", "ENDS_AT", "DAILY_CNY", "TOTAL_CNY")
    values = [os.environ.get("BLUEPULSE_TRIAL_" + name) for name in names]
    if not any(values):
        return None
    if not all(values):
        raise ValueError("trial_budget_incomplete")
    start, end = (datetime.fromisoformat(value) for value in values[:2])
    daily, total = (Decimal(value) for value in values[2:])
    if (start.tzinfo is None or end.tzinfo is None or end <= start or
            not daily.is_finite() or not total.is_finite() or daily <= 0 or total <= 0):
        raise ValueError("trial_budget_invalid")
    return {"started_at": start.isoformat(), "ends_at": end.isoformat(),
            "daily_cny": str(daily), "total_cny": str(total),
            "peak_collection_minutes": 120, "offpeak_collection_minutes": 45,
            "pricing": "deepseek-flash-rmb-2026-12-01-peak-protection"}


def collection_interval(at):
    local = utc(at).astimezone(timezone(timedelta(hours=8)))
    # Holidays on weekdays conservatively retain the slower peak schedule.
    peak = local.weekday() < 5 and (9 <= local.hour < 12 or 14 <= local.hour < 18)
    return 120 if peak else 45


def next_collection_at(completed_at):
    completed_at = utc(completed_at)
    local = completed_at.astimezone(timezone(timedelta(hours=8)))
    candidates = {completed_at + timedelta(minutes=value) for value in (45, 120)}
    for day in range(2):
        for hour in (0, 9, 12, 14, 18):
            candidates.add((local + timedelta(days=day)).replace(hour=hour, minute=0, second=0, microsecond=0))
    # Re-evaluate cadence at the prospective fetch time, including transitions
    # to peak/off-peak, rather than blindly carrying the old interval across.
    return utc(min(at for at in candidates if at > completed_at and
                   at - completed_at >= timedelta(minutes=collection_interval(at))))


def request_bound(payload):
    # UTF-8 byte count bounds text tokens conservatively. Allow ample framing
    # overhead and reserve the entire requested output, with thinking disabled.
    if (payload.get("model") != "deepseek-flash" or
            payload.get("thinking") != {"type": "disabled"} or
            type(payload.get("max_tokens")) is not int or payload["max_tokens"] <= 0):
        return None
    inputs = len(json.dumps(payload, ensure_ascii=False).encode("utf-8")) + 2048
    outputs = payload["max_tokens"]
    return {"reserved_cny": str(Decimal(inputs * 2 + outputs * 8) / 1_000_000),
            "input_token_bound": inputs, "output_token_bound": outputs}


def protected_cost(attempt):
    data = attempt.response or {}
    reservation = data.get("trial_budget")
    if not reservation:
        return None
    bound = Decimal(reservation["reserved_cny"])
    try:
        usage = json.loads(data["body"])["usage"]
        inputs, outputs = usage["prompt_tokens"], usage["completion_tokens"]
        if type(inputs) is not int or type(outputs) is not int or min(inputs, outputs) < 0:
            return bound
        # Keep peak uncached rates even during off-peak/cache hits. This is a
        # protection ledger, not a claim about the provider's actual deduction.
        return Decimal(inputs * 2 + outputs * 8) / 1_000_000
    except (KeyError, ValueError, TypeError):
        return bound


def reserve(session, service, now, bound):
    from .receipts import BudgetWait

    config = configuration()
    if config is None:
        return None
    start, end = (utc(datetime.fromisoformat(config[key])) for key in ("started_at", "ends_at"))
    now = utc(now)
    if not start <= now < end:
        raise BudgetWait("trial_outside_window", retry_after=3600)
    if service != "api.deepseek.com" or bound is None:
        raise BudgetWait("trial_unpriced_model", retry_after=3600)
    daily = total = Decimal(0)
    for attempt in session.scalars(select(PaidAttempt).where(PaidAttempt.sent_at >= start)):
        cost = protected_cost(attempt)
        if cost is None:
            # Another code path/provider must not bypass the trial ledger.
            raise BudgetWait("trial_unpriced_attempt", retry_after=3600)
        total += cost
        outstanding = attempt.status != "received" or not (attempt.response or {}).get("body")
        if utc(attempt.sent_at) > now - timedelta(hours=24) or outstanding:
            daily += cost
    amount = Decimal(bound["reserved_cny"])
    if daily + amount > Decimal(config["daily_cny"]):
        raise BudgetWait("trial_daily_cny", retry_after=600)
    if total + amount > Decimal(config["total_cny"]):
        raise BudgetWait("trial_total_cny", retry_after=3600)
    return {**bound, "pricing": config["pricing"]}
