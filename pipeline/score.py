"""Compute task scores from data/records/<task>.csv and the model registry.

Method (docs/method/forecasting.md, the same for every task):
  1. keep each source's main ordering, restricted to entries mapped to a foundation model;
     when several entries of one source map to the same model (for example one per
     classifier head), only the best-placed one counts;
  2. 0-100 by position: 1st = 100, last = 0, equal steps (a lone model gets 100);
  3. task score = plain average over the model's sources;
  4. ranked only with at least MIN_SOURCES[task] sources; others are provisional.

Run from the repository root:  python3 -m pipeline.score
Writes data/scores/<task>.csv (score as shown, score_exact before rounding, for the overall score) and prints entries that are not in data/aliases.csv.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict

from .common import DATA

# Maintainer decisions, 2026-12-20: 2 sources in forecasting, 1 in the two tasks with only two sources.
MIN_SOURCES = {"forecasting": 2, "anomaly_detection": 1, "classification": 1}


def load_registry():
    models = {r["model_id"]: r for r in csv.DictReader(open(DATA / "models.csv"))}
    aliases = {}
    for r in csv.DictReader(open(DATA / "aliases.csv")):
        aliases[(r["source"], r["name"])] = r["model_id"]  # empty model_id = reviewed, not a foundation model
        if r["model_id"] and r["model_id"] not in models:
            sys.exit(f"aliases.csv: unknown model_id {r['model_id']!r} for {r['source']}/{r['name']}")
    return models, aliases


def position_scores(entries: list[dict]) -> dict[str, float]:
    """entries are in the source's order; returns model_id -> 0-100."""
    n = len(entries)
    if n == 1:
        return {entries[0]["model_id"]: 100.0}
    return {e["model_id"]: 100.0 * (n - 1 - i) / (n - 1) for i, e in enumerate(entries)}


def score_task(task: str, models: dict, aliases: dict) -> list[dict]:
    path = DATA / "records" / f"{task}.csv"
    if not path.exists():
        return []
    records = list(csv.DictReader(open(path)))

    unreviewed = [r for r in records if (r["source"], r["name"]) not in aliases]
    by_source: dict[str, list[dict]] = defaultdict(list)
    for r in sorted(records, key=lambda r: (r["source"], int(r["order"]))):
        mid = aliases.get((r["source"], r["name"]))
        if not mid:
            continue
        if any(e["model_id"] == mid for e in by_source[r["source"]]):
            print(f"  {task}/{r['source']}: {r['name']!r} not counted, a better-placed entry of {mid} counts")
            continue
        by_source[r["source"]].append({**r, "model_id": mid})

    per_model: dict[str, dict[str, float]] = defaultdict(dict)
    for s, es in by_source.items():
        for mid, v in position_scores(es).items():
            per_model[mid][s] = v

    rows = []
    for mid, vals in per_model.items():
        score = sum(vals.values()) / len(vals)
        rows.append({"model_id": mid, "name": models[mid]["name"], "organization": models[mid]["organization"],
                     "score": round(score, 1), "score_exact": round(score, 6), "n_sources": len(vals),
                     "ranked": len(vals) >= MIN_SOURCES[task],
                     "per_source": json.dumps({k: round(v, 1) for k, v in sorted(vals.items())})})
    rows.sort(key=lambda r: (not r["ranked"], -r["score"], r["name"]))
    rank = 0
    for r in rows:
        r["rank"] = (rank := rank + 1) if r["ranked"] else ""

    out = DATA / "scores" / f"{task}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, ["rank", "model_id", "name", "organization", "score", "score_exact", "n_sources", "ranked", "per_source"])
        w.writeheader()
        w.writerows(rows)

    print(f"{task}: {sum(r['ranked'] for r in rows)} ranked, {sum(not r['ranked'] for r in rows)} provisional -> {out}")
    if unreviewed:
        print(f"\n{len(unreviewed)} {task} entries not in data/aliases.csv "
              "(add them, with an empty model_id if not a foundation model):")
        for r in unreviewed:
            print(f"  {r['source']}\t{r['name']}\t{r['label']}")
    return unreviewed


def main() -> int:
    models, aliases = load_registry()
    unreviewed = []
    for task in MIN_SOURCES:
        unreviewed += score_task(task, models, aliases)
    return 1 if unreviewed else 0


if __name__ == "__main__":
    sys.exit(main())
