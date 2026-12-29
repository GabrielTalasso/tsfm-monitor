"""Collect, for every source entry, the model link the source publishes (weights repo or page).

Used to build data/aliases.csv: two names that point to the same weights are the same model.
Run from the repository root:  python3 -m pipeline.evidence > /tmp/evidence.tsv
"""
from __future__ import annotations

import csv
import json
import re
import sys

import yaml

from .common import DATA, Fetcher, hf_file, hf_tree


def repo_id(url: str | None) -> str:
    """'https://huggingface.co/amazon/chronos-2' -> 'amazon/chronos-2' (lowercase)."""
    if not url:
        return ""
    u = url.strip()
    m = re.search(r"huggingface\.co/(?!spaces/|datasets/|papers/)([\w.-]+/[\w.-]+)", u)
    if m:
        return m.group(1).lower()
    m = re.search(r"github\.com/([\w.-]+/[\w.-]+)", u)
    if m:
        return "github:" + m.group(1).lower()
    if re.fullmatch(r"[\w.-]+/[\w.-]+", u):
        return u.lower()
    return u


def links(fetch: Fetcher) -> dict[tuple[str, str], str]:
    out: dict[tuple[str, str], str] = {}
    # GIFT-Eval: config.json model_link
    tree = hf_tree(fetch, "spaces", "Salesforce/GIFT-Eval", "results", recursive=True)
    for t in tree:
        if t["path"].endswith("/config.json"):
            c = json.loads(fetch.bytes(hf_file("spaces", "Salesforce/GIFT-Eval", t["path"])))
            out[("gift-eval", c["model"])] = c.get("model_link", "")
    # fev-bench: models.yaml url, stored in the record's flags by the extractor
    for r in csv.DictReader(open(DATA / "records" / "forecasting.csv")):
        if r["source"] == "fev-bench":
            out[("fev-bench", r["name"])] = json.loads(r["flags"]).get("url", "")
    # TS-Arena: readable_id when it looks like a repo id
    for r in fetch.json("https://ts-arena.live/api/v1/models/arena-scores")["rankings"]:
        rid = r.get("readable_id") or ""
        out[("ts-arena", r["model_name"])] = rid if "/" in rid else ""
    # CAFE: results/models.csv weights column
    t = fetch.text("https://raw.githubusercontent.com/Forgis-Labs/CAFE/main/results/models.csv")
    for r in csv.DictReader(t.splitlines()):
        out[("cafe", r["model"])] = r.get("weights", "")
    # CREF: models.toml url
    cur = None
    for line in fetch.text("https://huggingface.co/spaces/autogluon/fev-bench/resolve/main/cref/models.toml").splitlines():
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            cur = s.strip("[]").strip('"')
        elif cur and s.startswith("url") and "=" in s:
            out[("cref", cur)] = s.split("=", 1)[1].strip().strip('"')
    # TIME: metadata.yaml url
    for t in hf_tree(fetch, "datasets", "Real-TSF/TIME-Output", "results"):
        if t["type"] != "directory":
            continue
        m = t["path"].split("/")[-1]
        try:
            y = yaml.safe_load(fetch.text(hf_file("datasets", "Real-TSF/TIME-Output", f"results/{m}/metadata.yaml"))) or {}
        except Exception:
            y = {}
        out[("time", m)] = y.get("url", "") or ""
    return out


def main() -> None:
    fetch = Fetcher()
    L = links(fetch)
    w = csv.writer(sys.stdout, delimiter="\t")
    w.writerow(["source", "name", "label", "org", "link", "repo"])
    for r in csv.DictReader(open(DATA / "records" / "forecasting.csv")):
        f = json.loads(r["flags"])
        link = L.get((r["source"], r["name"]), "")
        w.writerow([r["source"], r["name"], r["label"], f.get("org", ""), link, repo_id(link)])


if __name__ == "__main__":
    main()
