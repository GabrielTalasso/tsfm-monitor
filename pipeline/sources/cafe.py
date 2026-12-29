"""CAFE by Forgis. One board, three parts, each ordered by its own score, highest first:
C (classification, balanced accuracy), A (anomaly identification, VUS-PR) and
FE (forecasting events, AUROC), all chance-normalised so that 0.5 is chance.
The FE part counts as forecasting by the maintainer's decision.
"""
from __future__ import annotations

from ..common import Entry, Fetcher

URL = "https://huggingface.co/spaces/Forgis/CAFE-leaderboard/resolve/main/board.json"
SOURCE = {
    "id": "cafe",
    "name": "CAFE (Forgis)",
    "url": "https://huggingface.co/spaces/Forgis/CAFE-leaderboard",
    "maintainer": "Forgis",
    "ordering": "FE score descending (forecasting events, chance-normalised AUROC)",
}
PARTS = {
    "FE": "FE (chance-normalised AUROC)",
    "A": "A (chance-normalised VUS-PR)",
    "C": "C (chance-normalised balanced accuracy)",
}
ORDERING = {
    "FE": SOURCE["ordering"],
    "A": "A score descending (anomaly identification, chance-normalised VUS-PR)",
    "C": "C score descending (classification, chance-normalised balanced accuracy)",
}


def part_entries(fetch: Fetcher, part: str) -> list[Entry]:
    rows = [r for r in fetch.json(URL)["rows"] if r.get(part) is not None]
    rows.sort(key=lambda r: -r[part])
    return [
        Entry(source=SOURCE["id"], order=i + 1, name=r["model"], label=r.get("status", ""),
              metric=PARTS[part], value=r[part], higher_is_better=True,
              flags={"org": r.get("developer") or "", "parameters": r.get("parameters")})
        for i, r in enumerate(rows)
    ]


def entries(fetch: Fetcher) -> list[Entry]:
    return part_entries(fetch, "FE")
