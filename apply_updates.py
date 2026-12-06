#!/usr/bin/env python3
"""Merge a research patch into data.json, then the dashboard can be rebuilt.

Usage:
    python3 apply_updates.py patch.json [--dry-run]

Patch shape (all keys optional except at least one of updates / aiFeatures):

{
  "runDate": "2026-12-07",
  "updates": [
    {
      "vendor": "Toast",                 # slug or name, case-insensitive
      "title": "Toast launches …",
      "summary": "One or two sentences.",
      "publishedDate": "2026-12-05",     # defaults to runDate
      "category": "product_launch",       # product_launch | partnership | funding |
                                          # market_move | ai_feature | pricing | other
      "impact": "high",                   # high | medium | low
      "sourceUrl": "https://…",
      "sourceName": "Vendor newsroom"
    }
  ],
  "aiFeatures": [
    {
      "vendor": "Toast",
      "featureName": "Toast IQ forecasting",
      "category": "forecasting",          # reporting | reconciliation | forecasting |
                                          # anomaly_detection | assistant | other
      "description": "One sentence.",
      "announcedDate": "2026-12-05",
      "sourceUrl": "https://…"
    }
  ],
  "vendors": [
    { "vendor": "Toast", "aiMaturity": "advanced" }   # none | basic | advanced
  ]
}

Duplicates are skipped by (vendor, title) for updates and (vendor, featureName) for
AI features, so a patch can safely repeat items seen in an earlier cycle.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent
DATA_PATH = ROOT / "data.json"

CATEGORIES = {
    "product_launch", "partnership", "funding", "market_move",
    "ai_feature", "pricing", "other",
}
IMPACTS = {"high", "medium", "low"}
MATURITY = {"none", "basic", "advanced"}


def norm(value: str) -> str:
    """Normalise a title/name for duplicate detection."""
    return re.sub(r"[^a-z0-9]+", " ", str(value or "").lower()).strip()


def iso_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def resolve_vendor(vendors: list[dict], key: str) -> dict | None:
    wanted = norm(key)
    for v in vendors:
        if norm(v.get("slug")) == wanted or norm(v.get("name")) == wanted:
            return v
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description="Merge a research patch into data.json")
    ap.add_argument("patch", help="path to the patch JSON file")
    ap.add_argument("--dry-run", action="store_true", help="report changes without writing")
    args = ap.parse_args()

    data = json.loads(DATA_PATH.read_text())
    patch = json.loads(Path(args.patch).read_text())

    vendors = data["vendors"]
    updates = data["updates"]
    features = data["aiFeatures"]
    run_date = patch.get("runDate") or datetime.now(timezone.utc).date().isoformat()

    added_updates, skipped_updates = 0, 0
    added_features, skipped_features = 0, 0
    maturity_changes: list[str] = []
    problems: list[str] = []

    seen_updates = {(u.get("vendorId"), norm(u.get("title"))) for u in updates}
    seen_features = {(f.get("vendorId"), norm(f.get("featureName"))) for f in features}
    next_update_id = max([u.get("id", 0) for u in updates] + [0]) + 1
    next_feature_id = max([f.get("id", 0) for f in features] + [0]) + 1

    for item in patch.get("updates", []):
        vendor = resolve_vendor(vendors, item.get("vendor", ""))
        if not vendor:
            problems.append(f"unknown vendor: {item.get('vendor')!r}")
            continue
        key = (vendor["id"], norm(item.get("title")))
        if key in seen_updates:
            skipped_updates += 1
            continue
        impact = str(item.get("impact", "medium")).lower()
        category = str(item.get("category", "other")).lower()
        updates.append({
            "id": next_update_id,
            "vendorId": vendor["id"],
            "weekOf": item.get("weekOf") or run_date,
            "publishedDate": item.get("publishedDate") or run_date,
            "title": item["title"],
            "summary": item.get("summary", ""),
            "category": category if category in CATEGORIES else "other",
            "impact": impact if impact in IMPACTS else "medium",
            "sourceUrl": item.get("sourceUrl", ""),
            "sourceName": item.get("sourceName", ""),
        })
        seen_updates.add(key)
        next_update_id += 1
        added_updates += 1

    for item in patch.get("aiFeatures", []):
        vendor = resolve_vendor(vendors, item.get("vendor", ""))
        if not vendor:
            problems.append(f"unknown vendor: {item.get('vendor')!r}")
            continue
        key = (vendor["id"], norm(item.get("featureName")))
        if key in seen_features:
            skipped_features += 1
            continue
        features.append({
            "id": next_feature_id,
            "vendorId": vendor["id"],
            "featureName": item["featureName"],
            "category": item.get("category", "other"),
            "description": item.get("description", ""),
            "announcedDate": item.get("announcedDate") or run_date,
            "sourceUrl": item.get("sourceUrl", ""),
        })
        seen_features.add(key)
        next_feature_id += 1
        added_features += 1

    for item in patch.get("vendors", []):
        vendor = resolve_vendor(vendors, item.get("vendor", ""))
        if not vendor:
            problems.append(f"unknown vendor: {item.get('vendor')!r}")
            continue
        level = str(item.get("aiMaturity", "")).lower()
        if level not in MATURITY:
            problems.append(f"bad aiMaturity for {vendor['name']}: {level!r}")
            continue
        if vendor.get("aiMaturity") != level:
            maturity_changes.append(f"{vendor['name']}: {vendor.get('aiMaturity','none')} -> {level}")
            vendor["aiMaturity"] = level

    latest_week = max([u.get("weekOf", "") for u in updates] + [run_date])
    this_cycle = [u for u in updates if u.get("weekOf") == latest_week]
    now = iso_now()
    data["summary"] = {
        "vendorCount": len(vendors),
        "updateCount": len(updates),
        "aiFeatureCount": len(features),
        "latestWeek": latest_week,
        "updatesThisWeek": len(this_cycle),
        "highImpactThisWeek": sum(1 for u in this_cycle if u.get("impact") == "high"),
        "lastRunAt": now,
    }
    data["generatedAt"] = now

    report = {
        "runDate": run_date,
        "addedUpdates": added_updates,
        "skippedUpdates": skipped_updates,
        "addedAiFeatures": added_features,
        "skippedAiFeatures": skipped_features,
        "maturityChanges": maturity_changes,
        "problems": problems,
        "totals": {
            "vendors": data["summary"]["vendorCount"],
            "updates": data["summary"]["updateCount"],
            "aiFeatures": data["summary"]["aiFeatureCount"],
        },
    }

    if not args.dry_run:
        DATA_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
