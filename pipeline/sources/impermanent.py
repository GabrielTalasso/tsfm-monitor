"""Impermanent (TimeCopilot): the order of the summary table embedded in the page."""
from __future__ import annotations

import json
import re

from ..common import Entry, Fetcher

URL = "https://impermanent.timecopilot.dev/"
SOURCE = {
    "id": "impermanent",
    "name": "Impermanent",
    "url": URL,
    "maintainer": "TimeCopilot",
    "ordering": "Order of the page's summary table",
}
MEDALS = re.compile(r"^[\U0001F947\U0001F948\U0001F949]\s*")


def _data(html: str) -> dict:
    start = html.index("const DATA = ") + len("const DATA = ")
    obj, _ = json.JSONDecoder().raw_decode(html[start:])
    return obj


def entries(fetch: Fetcher) -> list[Entry]:
    data = _data(fetch.text(URL))
    return [
        Entry(source=SOURCE["id"], order=i + 1, name=MEDALS.sub("", r["model"]), label="",
              metric="summary order", value=None, higher_is_better=True,
              flags={"avg_mase": r.get("avg_mase"), "avg_crps": r.get("avg_crps"),
                     "last_cutoff": max(data.get("cutoffs") or [""])})
        for i, r in enumerate(data["summary"])
    ]
