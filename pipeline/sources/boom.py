"""BOOM (Datadog): the Space's app.py sorts BOOM_leaderboard.csv by 'Rank' ascending."""
from __future__ import annotations

import csv
import io

from ..common import Entry, Fetcher, hf_file

REPO = "Datadog/BOOM"
SOURCE = {
    "id": "boom",
    "name": "BOOM",
    "url": "https://huggingface.co/spaces/Datadog/BOOM",
    "maintainer": "Datadog",
    "ordering": "Rank ascending (mean rank over series)",
}
STATISTICAL = {"autoarima", "autoets", "autotheta", "seasonalnaive"}


def entries(fetch: Fetcher) -> list[Entry]:
    text = fetch.text(hf_file("spaces", REPO, "results/leaderboards/BOOM_leaderboard.csv"))
    rows = sorted(csv.DictReader(io.StringIO(text)), key=lambda r: float(r["Rank"]))
    return [
        Entry(source=SOURCE["id"], order=i + 1, name=r["model"],
              label="statistical" if r["model"].lower() in STATISTICAL else "",
              metric="mean rank", value=float(r["Rank"]), higher_is_better=False,
              flags={"CRPS": r.get("CRPS"), "MASE": r.get("MASE")})
        for i, r in enumerate(rows)
    ]
