"""Read-only demo API evidence; does not invoke any model or collector."""
import json
from pathlib import Path
import httpx

root = Path(__file__).resolve().parents[1]
evidence = {}
with httpx.Client(base_url="http://127.0.0.1:3000/api/bluepulse", timeout=60, trust_env=False) as client:
    for kind in ("weekly", "monthly"):
        response = client.get(f"/site/reports/{kind}/latest-page")
        response.raise_for_status()
        page = response.json()
        evidence[kind] = {"latest": page, "details": [], "navigation": []}
        for entry in page["index"]:
            for suffix, bucket in ((entry["key"], "details"), ("navigation/" + entry["key"], "navigation")):
                result = client.get(f"/site/reports/{kind}/{suffix}")
                result.raise_for_status()
                evidence[kind][bucket].append(result.json())
    for path in ("/home/featured", "/site/timeline?limit=40", "/site/stats"):
        response = client.get(path)
        response.raise_for_status()
        evidence[path] = response.json()
(root / "backend/data/demo-api-verification.json").write_text(
    json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"weekly": len(evidence["weekly"]["details"]), "monthly": len(evidence["monthly"]["details"]),
                  "featured": len(evidence["/home/featured"]["items"])}, ensure_ascii=False))
