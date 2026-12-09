"""Read-only local trial cost/queue summary; no provider requests."""
import argparse
from collections import Counter
from datetime import UTC, datetime
from decimal import Decimal
import json
from pathlib import Path
import sqlite3
from types import SimpleNamespace

from .collection_version import sqlite_database_path
from .db import database_url
from .models import now_utc
from .trial_budget import configuration, protected_cost


def summary():
    config = configuration()
    if config is None:
        raise ValueError("trial_configuration_required")
    path = sqlite_database_path(database_url())
    if path is None:
        raise ValueError("sqlite_trial_required")
    connection = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    try:
        start = datetime.fromisoformat(config["started_at"]).astimezone(UTC).replace(tzinfo=None).isoformat(' ')
        rows = connection.execute("SELECT status, response, sent_at FROM paid_attempts WHERE sent_at >= ?", (start,)).fetchall()
        costs = [protected_cost(SimpleNamespace(response=json.loads(row["response"]) if row["response"] else None)) for row in rows]
        return {"generated_at": now_utc().isoformat(), "configuration": config,
                "attempts": len(rows), "attempt_status": dict(Counter(row["status"] for row in rows)),
                "protected_cny": str(sum((cost for cost in costs if cost is not None), Decimal(0))),
                "unpriced_attempts": sum(cost is None for cost in costs),
                "note": "Peak uncached protection estimate; missing usage retains full reservation. Provider deduction is separate.",
                "jobs": [dict(row) for row in connection.execute("SELECT kind, status, count(*) AS count FROM work_items GROUP BY kind, status")],
                "sources": [dict(row) for row in connection.execute("SELECT slug, enabled, interval_minutes, next_fetch_at, collection_failures FROM sources")]}
    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(summary(), ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
