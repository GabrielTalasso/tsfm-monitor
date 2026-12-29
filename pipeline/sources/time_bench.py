"""TIME (Real-TSF): reproduces the Space's overall leaderboard, sorted by MASE (norm.) ascending.

Checked 2026-12-20. Space src/utils.py: per (model, dataset/freq, horizon), MASE = nanmean of
metrics.npz['MASE']. src/leaderboard.py: divide by seasonal_naive per (dataset_id, horizon),
drop configurations without a baseline, geometric mean per model ignoring NaN, sort ascending.
"""
from __future__ import annotations

import io
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from ..common import Entry, Fetcher, hf_file, hf_tree

REPO = "Real-TSF/TIME-Output"
SOURCE = {
    "id": "time",
    "name": "TIME",
    "url": "https://huggingface.co/spaces/Real-TSF/TIME-leaderboard",
    "maintainer": "Real-TSF (authors of the TIME benchmark)",
    "ordering": "MASE normalised by Seasonal Naive, geometric mean, ascending",
}
BASELINE = "seasonal_naive"


def entries(fetch: Fetcher) -> list[Entry]:
    models = [t["path"].split("/")[-1] for t in hf_tree(fetch, "datasets", REPO, "results") if t["type"] == "directory"]
    meta, jobs = {}, []
    for m in models:
        for t in hf_tree(fetch, "datasets", REPO, f"results/{m}", recursive=True):
            p = t["path"]
            if p.endswith("/metadata.yaml") and p.count("/") == 2:
                meta[m] = fetch.text(hf_file("datasets", REPO, p))
            if p.endswith("/metrics.npz") and p.split("/")[4] in ("short", "medium", "long"):
                jobs.append((m, p))

    def load(job):
        m, p = job
        _, _, dataset, freq, horizon, _ = p.split("/")
        arr = np.load(io.BytesIO(fetch.bytes(hf_file("datasets", REPO, p))))
        mase = np.nanmean(arr["MASE"]) if "MASE" in arr.files else np.nan
        return {"model": m, "dataset_id": f"{dataset}/{freq}", "horizon": horizon, "MASE": mase}

    with ThreadPoolExecutor(max_workers=6) as pool:  # about 5,500 small files
        rows = list(pool.map(load, jobs))
    df = pd.DataFrame(rows)
    base = df[df["model"] == BASELINE].set_index(["dataset_id", "horizon"])["MASE"]
    df = df.join(base.rename("base"), on=["dataset_id", "horizon"], how="inner")
    df["norm"] = np.where((df["base"] != 0) & df["base"].notna(), df["MASE"] / df["base"], np.nan)
    df["norm"] = df["norm"].replace([np.inf, -np.inf], np.nan)

    def gmean(x):
        x = x.dropna()
        return float(np.exp(np.log(x).mean())) if len(x) else np.nan

    score = df.groupby("model")["norm"].agg(gmean).sort_values(kind="stable")
    org = {m: _yaml_field(meta.get(m, ""), "organization") for m in score.index}
    return [
        Entry(source=SOURCE["id"], order=i + 1, name=m, label="baseline" if m == BASELINE else "",
              metric="MASE (norm.)", value=v, higher_is_better=False, flags={"org": org.get(m, "")})
        for i, (m, v) in enumerate(score.items())
    ]


def _yaml_field(text: str, key: str) -> str:
    for line in text.splitlines():
        if line.strip().startswith(key + ":"):
            return line.split(":", 1)[1].strip().strip("\"'")
    return ""
