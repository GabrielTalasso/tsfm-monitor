"""Shared helpers: cached downloads and the Entry record."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
DATA = ROOT / "data"
USER_AGENT = "tsfm-monitor-pipeline"
TODAY = dt.date.today().isoformat()


@dataclass
class Entry:
    """One row of a source's main ordering, exactly as the source shows it."""

    source: str
    order: int  # 1 = first in the source's main ordering, over every displayed entry
    name: str  # model name as the source writes it
    label: str  # the source's own type label for the entry (e.g. "pretrained", "agentic")
    metric: str  # what the ordering is based on
    value: float | None  # the ordering value, as published or recomputed from published data
    higher_is_better: bool
    flags: dict = field(default_factory=dict)  # e.g. {"leakage": "Yes"}


class Fetcher:
    """Downloads files into cache/<date>/ so one run sees one consistent snapshot."""

    def __init__(self, day: str = TODAY, refresh: bool = False):
        self.dir = CACHE / day
        self.refresh = refresh

    def path(self, url: str) -> Path:
        name = hashlib.sha1(url.encode()).hexdigest()[:16] + "_" + Path(urllib.parse.urlparse(url).path).name[-60:]
        return self.dir / name

    def bytes(self, url: str) -> bytes:
        p = self.path(url)
        if p.exists() and not self.refresh:
            return p.read_bytes()
        for attempt in range(8):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=120) as r:
                    data = r.read()
                break
            except urllib.error.HTTPError as e:
                if e.code not in (429, 500, 502, 503, 504) or attempt == 7:
                    raise
                wait = e.headers.get("Retry-After")
                time.sleep(float(wait) if wait and wait.isdigit() else 15 * (attempt + 1))
            except (urllib.error.URLError, TimeoutError):
                if attempt == 7:
                    raise
                time.sleep(5 * (attempt + 1))
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        return data

    def text(self, url: str) -> str:
        return self.bytes(url).decode("utf-8")

    def json(self, url: str):
        return json.loads(self.bytes(url))

    def file(self, url: str) -> Path:
        self.bytes(url)
        return self.path(url)


def hf_tree(fetch: Fetcher, kind: str, repo: str, path: str = "", recursive: bool = False) -> list[dict]:
    """List files of a Hugging Face Space or dataset (kind = 'spaces' or 'datasets')."""
    url = f"https://huggingface.co/api/{kind}/{repo}/tree/main/{urllib.parse.quote(path)}"
    if recursive:
        url += "?recursive=true"
    out, page = [], url
    while page:
        req = urllib.request.Request(page, headers={"User-Agent": USER_AGENT})
        p = fetch.path(page)
        if p.exists() and not fetch.refresh:
            body, nxt = p.read_bytes(), None
            meta = p.with_suffix(".next")
            nxt = meta.read_text() or None if meta.exists() else None
        else:
            with urllib.request.urlopen(req, timeout=120) as r:
                body = r.read()
                link = r.headers.get("Link", "")
            nxt = None
            if 'rel="next"' in link:
                nxt = link.split(";")[0].strip("<> ")
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(body)
            p.with_suffix(".next").write_text(nxt or "")
        out += json.loads(body)
        page = nxt
    return out


def hf_file(kind: str, repo: str, path: str) -> str:
    """Download URL of one file in a Hugging Face repo."""
    prefix = "spaces/" if kind == "spaces" else "datasets/" if kind == "datasets" else ""
    return f"https://huggingface.co/{prefix}{repo}/resolve/main/{urllib.parse.quote(path)}"
