"""TSC-FM (DMIR Lab, GDUT, with Huawei Noah's Ark Lab): classification.

The leaderboard page embeds its rows in the Next.js payload (`standardEntries`).
The main view is the Overall track, ordered by the source's `rank`, which follows
average accuracy over 220 datasets, highest first. One model can appear several
times, once per classifier put on top of it (for example Mantis+LR, Mantis+RF).
"""
from __future__ import annotations

import json
import re

from ..common import Entry, Fetcher

URL = "https://tsc-fm.github.io/leaderboard/"
SOURCE = {
    "id": "tsc-fm",
    "name": "TSC-FM",
    "url": URL,
    "maintainer": "DMIR Lab (Guangdong University of Technology) and Huawei Noah's Ark Lab",
    "ordering": "Overall track, rank by average accuracy descending",
}


def entries(fetch: Fetcher) -> list[Entry]:
    page = fetch.text(URL)
    payload = "".join(json.loads(f'"{chunk}"') for chunk in
                      re.findall(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)', page))
    start = payload.index('"standardEntries":') + len('"standardEntries":')
    board, _ = json.JSONDecoder().raw_decode(payload[start:])
    rows = sorted(board["Overall"], key=lambda r: r["rank"])
    return [
        Entry(source=SOURCE["id"], order=i + 1, name=r["model"], label=r.get("category", ""),
              metric="average accuracy (%)", value=r["avgAccuracy"], higher_is_better=True,
              flags={"org": r.get("organization", ""), "evaluation": r.get("evaluationType", ""),
                     "coverage": r.get("coverage", ""), "checkpoint": r.get("checkpointUrl", ""),
                     "source_rank": r["rank"]})
        for i, r in enumerate(rows)
    ]
