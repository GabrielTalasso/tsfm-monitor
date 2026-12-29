"""TSB-AD (Datum Lab, Ohio State): anomaly detection.

The site embeds TSB-AD-updated.html, whose script sorts the rows by the TSB-AD-U
column (average VUS-PR on the univariate split), highest first, with "-" counted
as -1. JavaScript's sort is stable, so equal values keep the file's order.

Columns are found by their header, because the table gains columns over time
(2026-12-21: Category, Open Weights, Online and Code). The method name is read
from the cell's data-sort attribute, which leaves out the "new" badge.
"""
from __future__ import annotations

import html
import re

from ..common import Entry, Fetcher

URL = "https://raw.githubusercontent.com/TheDatumOrg/TSB-AD/main/docs/static/leaderboard/TSB-AD-updated.html"
SOURCE = {
    "id": "tsb-ad",
    "name": "TSB-AD",
    "url": "https://thedatumorg.github.io/TSB-AD/",
    "maintainer": "Datum Lab, Ohio State University",
    "ordering": "TSB-AD-U (average VUS-PR, univariate) descending, the table's default order",
}
# Columns kept as flags, besides the two scores; any of them may be absent.
FLAG_COLUMNS = {"Category": "category", "Pretrained": "pretrained", "Open Weights": "open_weights",
                "Online": "online", "Code": "code"}


def _text(cell: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", cell)).strip()


def _value(text: str) -> float | None:
    return None if text.strip() == "-" else float(text)


def _flag(text: str):
    return {"✓": True, "✗": False, "n/a": None}.get(text, text)


def entries(fetch: Fetcher) -> list[Entry]:
    page = fetch.text(URL)
    head = page[page.index("<thead"):page.index("</thead>")]
    columns = [_text(c) for c in re.findall(r"<th[^>]*>(.*?)</th>", head, re.S)]
    col = {name: i for i, name in enumerate(columns)}
    for needed in ("Method", "TSB-AD-U", "TSB-AD-M", "Pretrained"):
        if needed not in col:
            raise ValueError(f"TSB-AD table has no {needed!r} column; columns are {columns}")

    body = page[page.index("<tbody"):page.index("</tbody>")]
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", body, re.S):
        cells = re.findall(r"<td([^>]*)>(.*?)</td>", tr, re.S)
        if len(cells) < len(columns):
            continue
        attrs, first = cells[col["Method"]]
        sort_name = re.search(r'data-sort="([^"]*)"', attrs)
        name = html.unescape(sort_name.group(1)).strip() if sort_name else _text(first)
        rows.append((name, [_text(c) for _, c in cells]))
    rows.sort(key=lambda r: -(_value(r[1][col["TSB-AD-U"]]) if _value(r[1][col["TSB-AD-U"]]) is not None else -1))

    out = []
    for i, (name, c) in enumerate(rows):
        flags = {"TSB-AD-M": _value(c[col["TSB-AD-M"]])}
        flags.update({key: _flag(c[col[header]]) for header, key in FLAG_COLUMNS.items() if header in col})
        out.append(Entry(source=SOURCE["id"], order=i + 1, name=name,
                         label="pretrained" if c[col["Pretrained"]] == "✓" else "",
                         metric="TSB-AD-U (VUS-PR)", value=_value(c[col["TSB-AD-U"]]), higher_is_better=True,
                         flags=flags))
    return out
