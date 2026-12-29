"""fev-bench (AWS / AutoGluon): reproduces the Space's default leaderboard.

Checked 2026-12-20. Space fev_pages/fev_bench.py: metric = first of AVAILABLE_METRICS ('SQL'),
model types = DEFAULT_VISIBLE_MODEL_TYPES ('pretrained', 'task-specific', 'statistical'),
non-commercial included, sorted by SORT_COL = 'win_rate' descending. save_tables.py drops
models with `hidden: true` before any metric is computed. fev.analysis.leaderboard is called
with missing_strategy='impute', baseline 'Seasonal Naive', leakage imputation 'Chronos-Bolt',
relative errors clipped to [0.01, 100]; win rate counts ties as half a win.
"""
from __future__ import annotations

import io
import json
import urllib.request

import numpy as np
import pandas as pd
import yaml

from ..common import USER_AGENT, Entry, Fetcher

RAW = "https://raw.githubusercontent.com/autogluon/fev/main/benchmarks/fev_bench/"
LIST = "https://api.github.com/repos/autogluon/fev/contents/benchmarks/fev_bench/results?ref=main"
SOURCE = {
    "id": "fev-bench",
    "name": "fev-bench",
    "url": "https://huggingface.co/spaces/autogluon/fev-bench",
    "maintainer": "AWS (AutoGluon team)",
    "ordering": "Win rate on SQL, descending (Space default view)",
}
METRIC = "SQL"
BASELINE = "Seasonal Naive"
LEAKAGE_MODEL = "Chronos-Bolt"
DEFAULT_TYPES = {"pretrained", "task-specific", "statistical"}


def _win_rate(errors: np.ndarray) -> np.ndarray:
    a, b = errors[:, :, None], errors[:, None, :]
    wins = (a < b).mean(0) + 0.5 * (a == b).mean(0)
    np.fill_diagonal(wins, np.nan)
    return np.nanmean(wins, axis=1)


def entries(fetch: Fetcher) -> list[Entry]:
    files = [f["name"] for f in fetch.json(LIST) if f["name"].endswith(".csv")]
    meta = yaml.safe_load(fetch.text(RAW + "models.yaml"))
    frames, info = [], {}
    for f in sorted(files):
        stem = f[:-4]
        m = meta.get(stem) or {}
        if m.get("hidden"):
            continue
        t = pd.read_csv(io.BytesIO(fetch.bytes(RAW + "results/" + f)))
        name = t["model_name"].iloc[0]
        info[name] = {**m, "results_file": stem}
        frames.append(t)
    s = pd.concat(frames, ignore_index=True)
    keep = {n for n, m in info.items() if m.get("model_type") in DEFAULT_TYPES} | {BASELINE, LEAKAGE_MODEL}
    s = s[s["model_name"].isin(keep)]

    err = s.pivot(index="task_name", columns="model_name", values=METRIC).astype(float)
    err = err.div(err[BASELINE], axis=0)
    leak = s.pivot(index="task_name", columns="model_name", values="trained_on_this_dataset")
    leak = leak.reindex_like(err).astype("boolean").fillna(False).astype(bool)
    err = err.mask(leak, err[LEAKAGE_MODEL], axis=0)
    err = err.clip(lower=1e-2, upper=100).fillna(1.0)

    wr = pd.Series(_win_rate(err.to_numpy()), index=err.columns).sort_values(ascending=False, kind="stable")
    return [
        Entry(source=SOURCE["id"], order=i + 1, name=n, label=info.get(n, {}).get("model_type", ""),
              metric="win rate (SQL)", value=float(v), higher_is_better=True,
              flags={"org": info.get(n, {}).get("organization", ""),
                     "leaked_tasks": int(leak[n].sum()) if n in leak else 0,
                     "display_name": info.get(n, {}).get("display_name") or n,
                     "url": info.get(n, {}).get("url", ""), "results_file": info.get(n, {}).get("results_file", "")})
        for i, (n, v) in enumerate(wr.items())
    ]
