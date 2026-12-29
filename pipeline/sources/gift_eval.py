"""GIFT-Eval (Salesforce): reproduces the default view of the Space's overall tab.

Space code (checked 2026-12-20): app.py sorts the overall table by ['Test Leak.', 'MASE_Rank'],
with leakage ordered 'No', 'Yes', 'N/A'. MASE_Rank is computed in src/utils.py: results are
filled with the column mean, ranked per (dataset, term_length, frequency) with
rank(method='average', since the Space's change of 2026-12-28), then averaged per model. Only models with a config.json are shown
(inner merge in src/populate.py).
"""
from __future__ import annotations

import io
import json

import pandas as pd

from ..common import Entry, Fetcher, hf_file, hf_tree

REPO = "Salesforce/GIFT-Eval"
SOURCE = {
    "id": "gift-eval",
    "name": "GIFT-Eval",
    "url": "https://huggingface.co/spaces/Salesforce/GIFT-Eval",
    "maintainer": "Salesforce AI Research",
    "ordering": "Leakage group (No, Yes, N/A), then mean MASE rank ascending",
}
MASE = "eval_metrics/MASE[0.5]"
LEAK_ORDER = {"No": 0, "Yes": 1, "N/A": 2}


def _unify_freq(s: pd.Series) -> pd.Series:
    conv = {"T": "Minutely", "H": "Hourly", "D": "Daily", "W": "Weekly", "M": "Monthly",
            "Q": "Quarterly", "Y": "Yearly", "A": "Yearly", "S": "Secondly"}
    return s.str.replace(r"\d+", "", regex=True).str.split("-").str[0].replace(conv)


def entries(fetch: Fetcher) -> list[Entry]:
    tree = hf_tree(fetch, "spaces", REPO, "results", recursive=True)
    files = {t["path"] for t in tree if t["type"] == "file"}
    folders = sorted({p.rsplit("/", 1)[0] for p in files if p.endswith("/all_results.csv")})

    frames, configs = [], {}
    for folder in folders:
        frames.append(pd.read_csv(io.BytesIO(fetch.bytes(hf_file("spaces", REPO, folder + "/all_results.csv")))))
        if folder + "/config.json" in files:
            cfg = json.loads(fetch.bytes(hf_file("spaces", REPO, folder + "/config.json")))
            configs[cfg["model"]] = cfg

    df = pd.concat(frames, ignore_index=True).sort_values(["model", "dataset"]).reset_index(drop=True)
    df[["dataset", "frequency", "term_length"]] = df["dataset"].str.split("/", expand=True)
    df["frequency"] = _unify_freq(df["frequency"])
    df[MASE] = df[MASE].astype(float)
    df[MASE] = df[MASE].fillna(df[MASE].mean())
    df["Rank_MASE"] = df.groupby(["dataset", "term_length", "frequency"])[MASE].rank(method="average", ascending=True)
    mase_rank = df.groupby("model")["Rank_MASE"].mean()

    shown = [m for m in mase_rank.index if m in configs]  # inner merge with model info
    shown.sort(key=lambda m: (LEAK_ORDER.get(configs[m].get("testdata_leakage", "N/A"), 2), mase_rank[m]))
    return [
        Entry(source=SOURCE["id"], order=i + 1, name=m, label=configs[m].get("model_type", ""),
              metric="mean MASE rank", value=float(mase_rank[m]), higher_is_better=False,
              flags={"leakage": configs[m].get("testdata_leakage", "N/A"), "org": configs[m].get("org", "")})
        for i, m in enumerate(shown)
    ]
