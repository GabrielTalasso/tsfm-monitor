"""TS-Arena (Paderborn University): the API's own 'rank' field; reference track only."""
from __future__ import annotations

from ..common import Entry, Fetcher

API = "https://ts-arena.live/api/v1/models/arena-scores"
SOURCE = {
    "id": "ts-arena",
    "name": "TS-Arena",
    "url": "https://ts-arena.live/",
    "maintainer": "Paderborn University (DAG group)",
    "ordering": "Arena rank (API field 'rank'); reference track only",
}


def entries(fetch: Fetcher) -> list[Entry]:
    rows = [r for r in fetch.json(API)["rankings"] if r["track"] == "reference" and r["rank"] is not None]
    rows.sort(key=lambda r: r["rank"])
    return [
        Entry(source=SOURCE["id"], order=i + 1, name=r["model_name"], label=r["track"],
              metric="Arena Score", value=r["score"], higher_is_better=True,
              flags={"org": r.get("organization_name") or "", "provisional": r.get("provisional"),
                     "low_coverage": r.get("low_coverage"), "rank": r["rank"],
                     "calculation_date": r.get("calculation_date")})
        for i, r in enumerate(rows)
    ]
