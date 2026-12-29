"""Fetch every source and write its main ordering to data/records/<task>.csv.

Run from the repository root:  python3 -m pipeline.extract [--refresh] [--only gift-eval,...] [--task forecasting]
"""
from __future__ import annotations

import argparse
import csv
import functools
import json
import sys
import traceback

from .common import DATA, TODAY, Fetcher
from .sources import boom, cafe, cref, fev_bench, gift_eval, impermanent, time_bench, ts_arena, tsb_ad, tsc_fm

# task -> [(source metadata, function that returns the entries)]
TASKS = {
    "forecasting": [(m.SOURCE, m.entries) for m in
                    [gift_eval, fev_bench, time_bench, ts_arena, boom, cref, impermanent, cafe]],
    "anomaly_detection": [(tsb_ad.SOURCE, tsb_ad.entries),
                          ({**cafe.SOURCE, "ordering": cafe.ORDERING["A"]}, functools.partial(cafe.part_entries, part="A"))],
    "classification": [(tsc_fm.SOURCE, tsc_fm.entries),
                       ({**cafe.SOURCE, "ordering": cafe.ORDERING["C"]}, functools.partial(cafe.part_entries, part="C"))],
}
# Test-data leakage flags are not published until the maintainer has checked them
# (maintainer decision, 2026-12-29). They go to data/private/, which git ignores.
PRIVATE_FLAGS = ("leakage", "leaked_tasks")
FIELDS = ["source", "order", "name", "label", "metric", "value", "higher_is_better", "flags", "retrieved"]


def split_private(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """Take the leakage flags out of the records. Returns (public rows, private rows)."""
    public, private = [], []
    for r in rows:
        flags = json.loads(r["flags"])
        held = {k: flags.pop(k) for k in PRIVATE_FLAGS if k in flags}
        public.append({**r, "flags": json.dumps(flags, ensure_ascii=False, sort_keys=True)})
        if held:
            private.append({"source": r["source"], "name": r["name"], "flags": json.dumps(held, sort_keys=True),
                            "retrieved": r["retrieved"]})
    return public, private


def write_private(task: str, private: list[dict]) -> None:
    """Replace the rows of the sources in `private`; keep those of the other sources."""
    path = DATA / "private" / f"leakage-{task}.csv"
    new = {r["source"] for r in private}
    kept = [r for r in csv.DictReader(path.open()) if r["source"] not in new] if path.exists() else []
    if not private and not kept:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, ["source", "name", "flags", "retrieved"])
        w.writeheader()
        w.writerows(sorted(kept + private, key=lambda r: r["source"]))


def run_task(task: str, fetch: Fetcher, only: set[str]) -> list[str]:
    out = DATA / "records" / f"{task}.csv"
    old = []
    if only and out.exists():  # keep the other sources' rows when running a subset
        old = [r for r in csv.DictReader(out.open()) if r["source"] not in only]

    rows, sources, failed = list(old), [], []
    for meta, get in TASKS[task]:
        sid = meta["id"]
        if only and sid not in only:
            continue
        try:
            es = get(fetch)
        except Exception:
            traceback.print_exc()
            failed.append(f"{task}/{sid}")
            continue
        print(f"{task:18} {sid:12} {len(es):4} entries")
        sources.append({**meta, "retrieved": TODAY, "entries": len(es)})
        for e in es:
            rows.append({"source": e.source, "order": e.order, "name": e.name, "label": e.label,
                         "metric": e.metric, "value": "" if e.value is None else repr(e.value),
                         "higher_is_better": e.higher_is_better,
                         "flags": json.dumps(e.flags, ensure_ascii=False, sort_keys=True),
                         "retrieved": TODAY})

    rows, private = split_private(rows)
    write_private(task, private)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r["source"], int(r["order"]))))
    meta_path = DATA / "records" / f"{task}-sources.json"
    prev = {s["id"]: s for s in json.loads(meta_path.read_text())} if meta_path.exists() else {}
    prev.update({s["id"]: s for s in sources})
    meta_path.write_text(json.dumps(list(prev.values()), indent=2, ensure_ascii=False) + "\n")
    return failed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true", help="download again even if cached today")
    ap.add_argument("--only", default="", help="comma-separated source ids")
    ap.add_argument("--task", default="", help="comma-separated tasks (default: all)")
    args = ap.parse_args()
    fetch = Fetcher(refresh=args.refresh)
    only = set(filter(None, args.only.split(",")))
    tasks = [t for t in TASKS if not args.task or t in args.task.split(",")]
    failed = []
    for task in tasks:
        if only and not any(meta["id"] in only for meta, _ in TASKS[task]):
            continue
        failed += run_task(task, fetch, only)
    if failed:
        print("FAILED:", ", ".join(failed), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
