"""CREF (AWS): default view = 'Live' board, overall, MASE skill score descending, missing last.

Space code (checked 2026-12-20): cref/controls.py defaults to metric 'mase' and variant
'release' (v1/leaderboard); cref/views.py sorts by (score is not None, score) descending.
"""
from __future__ import annotations

from ..common import Entry, Fetcher

URL = "https://d2i4i33c3shekq.cloudfront.net/v1/leaderboard/latest.json"
MODELS = "https://huggingface.co/spaces/autogluon/fev-bench/resolve/main/cref/models.toml"
SOURCE = {
    "id": "cref",
    "name": "CREF",
    "url": "https://huggingface.co/spaces/autogluon/fev-bench",
    "maintainer": "AWS",
    "ordering": "MASE skill score descending (Live mode, overall board)",
}


def _types(fetch: Fetcher) -> dict[str, str]:
    import tomllib  # Python 3.11+; fall back to a minimal parser below
    return {k: v.get("type", "") for k, v in tomllib.loads(fetch.text(MODELS)).items()}


def _types_compat(fetch: Fetcher) -> dict[str, str]:
    try:
        return _types(fetch)
    except ModuleNotFoundError:
        out, cur = {}, None
        for line in fetch.text(MODELS).splitlines():
            line = line.strip()
            if line.startswith("[") and line.endswith("]"):
                cur = line.strip("[]").strip('"'); out[cur] = ""
            elif cur and line.startswith("type") and "=" in line:
                out[cur] = line.split("=", 1)[1].strip().strip('"')
        return out


def entries(fetch: Fetcher) -> list[Entry]:
    board = fetch.json(URL)
    rows = board["boards"]["overall"]["rankings"]
    types = _types_compat(fetch)

    def key(r):
        s = r["metrics"]["mase"]["skill_score"]
        return (s is not None, s or 0.0)

    rows = sorted(rows, key=key, reverse=True)
    return [
        Entry(source=SOURCE["id"], order=i + 1, name=r["model_id"], label=types.get(r["model_id"], ""),
              metric="MASE skill score", value=r["metrics"]["mase"]["skill_score"], higher_is_better=True,
              flags={"timestamp": board.get("timestamp"), "missing_count": r.get("missing_count")})
        for i, r in enumerate(rows)
    ]
