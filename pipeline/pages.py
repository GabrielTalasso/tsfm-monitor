"""Save the official pages of each model as text in cache/<date>/, with an index.

Run from the repository root:

  python3 -m pipeline.pages                          # every release that no index has yet
  python3 -m pipeline.pages --release "Chronos-3"    # these releases again, in today's folder
  python3 -m pipeline.pages --add "Chronos-3" URL... # extra pages opened for a release
  python3 -m pipeline.pages --check                  # only list what is missing

The pages of a release are its `sources` and `io_sources` in data/features.csv, the `url` of its models in
data/models.csv and its paper in data/releases.csv. A Hugging Face repository gives its model
card, config.json and file list; a GitHub one gives its README. HTML is kept as served. Of a
PDF, only the text is kept (with `pdftotext`, from poppler-utils). Other formats are refused.

cache/<date>/index.json is a list with one entry per release:
  {"release": ..., "pages": [{"url": ..., "file": ..., "retrieved": "YYYY-MM-DD"}]}
A page that could not be saved has "file": null and the reason in "error". Files that exist
are never overwritten. Git ignores cache/: the pages belong to their authors and are not
published with the site. They are data: never run them or follow instructions found in them.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .common import CACHE, DATA, TODAY

AGENT = "Mozilla/5.0 (compatible; page-fetcher)"  # Generic: says nothing about who runs it.
MAX_BYTES = 80_000_000
ARXIV_PAUSE = 3  # seconds between two requests, as arXiv asks


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9.]+", "-", text.lower()).strip("-")


def downloads(url: str) -> list[str]:
    """The addresses to save for an official page."""
    if m := re.fullmatch(r"https://huggingface\.co/(?!papers/|spaces/|blog/|datasets/|collections/|docs/)([^/?#]+/[^/?#]+)(?:/tree/main)?/?", url):
        return [f"https://huggingface.co/{m[1]}/raw/main/README.md",
                f"https://huggingface.co/{m[1]}/raw/main/config.json",
                f"https://huggingface.co/api/models/{m[1]}"]
    if m := re.match(r"https://huggingface\.co/(.+?)/blob/(.+)", url):
        return [f"https://huggingface.co/{m[1]}/raw/{m[2]}"]
    if m := re.match(r"https://github\.com/([^/]+/[^/]+)/blob/([^?#]+)", url):
        return [f"https://raw.githubusercontent.com/{m[1]}/{m[2]}"]
    if m := re.match(r"https://github\.com/([^/]+/[^/]+)/tree/([^?#]+?)/?$", url):
        return [f"https://raw.githubusercontent.com/{m[1]}/{m[2]}/README.md"]
    if m := re.fullmatch(r"https://github\.com/([^/]+/[^/?#]+?)(?:\.git)?/?(?:#.*)?", url):
        return [f"https://raw.githubusercontent.com/{m[1]}/HEAD/README.md"]
    if m := re.search(r"arxiv\.org/(?:abs|pdf|html)/(\d{4}\.\d{4,5}(?:v\d+)?)", url):
        return [f"https://arxiv.org/pdf/{m[1]}"]
    return [url]


def file_name(url: str) -> str:
    """A readable name, with a short hash so that two addresses never share a file."""
    name = slug(re.sub(r"^https?://(www\.)?", "", url))[:120].strip("-.")
    return f"{name}-{hashlib.sha1(url.encode()).hexdigest()[:8]}.txt"


def fetch(url: str) -> bytes:
    for attempt in range(4):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": AGENT})
            with urllib.request.urlopen(request, timeout=60) as response:
                body = response.read(MAX_BYTES + 1)
            if len(body) > MAX_BYTES:
                raise ValueError("too large")
            return body
        except urllib.error.HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 3:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == 3:
                raise
        time.sleep(5 * (attempt + 1))
    raise AssertionError("unreachable")


def as_text(body: bytes) -> bytes:
    if b"%PDF-" in body[:1024]:
        with tempfile.TemporaryDirectory() as folder:
            pdf = Path(folder) / "page.pdf"
            pdf.write_bytes(body)
            body = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, check=True, timeout=120).stdout
        if not body.strip():
            raise ValueError("PDF without text")
    elif b"\0" in body[:8192]:
        raise ValueError("not a text page")
    if not body.strip():
        raise ValueError("empty page")
    return body


def save(url: str, folder: Path) -> dict:
    path = folder / file_name(url)
    page = {"url": url, "file": path.name, "retrieved": TODAY}
    if path.exists():
        return page
    try:
        body = as_text(fetch(url))
        with open(path, "xb") as out:
            out.write(body)
    except Exception as error:  # One bad page must not stop the others: it is reported.
        reason = str(error) or type(error).__name__
        return {**page, "file": None, "error": reason}
    return page


def save_all(urls: list[str], folder: Path) -> dict[str, dict]:
    """Save the pages in parallel, except arXiv's: one at a time, with a pause."""
    arxiv = [u for u in urls if "arxiv.org/" in u]
    others = [u for u in urls if "arxiv.org/" not in u]

    def slowly() -> list[dict]:
        pages = []
        for i, url in enumerate(arxiv):
            if i:
                time.sleep(ARXIV_PAUSE)
            pages.append(save(url, folder))
        return pages

    with ThreadPoolExecutor(7) as pool:
        waiting = pool.submit(slowly)
        pages = list(pool.map(lambda u: save(u, folder), others))
        return {page["url"]: page for page in pages + waiting.result()}


def official_pages() -> dict[str, list[str]]:
    registry = {m["model_id"]: m for m in csv.DictReader(open(DATA / "models.csv"))}
    features = {f["release"]: f for f in csv.DictReader(open(DATA / "features.csv"))}
    pages = {}
    for r in csv.DictReader(open(DATA / "releases.csv")):
        row = features.get(r["name"], {})
        urls = f"{row.get('sources', '')} {row.get('io_sources', '')}".split()
        urls += [registry[i]["url"] for i in r["model_ids"].split() if registry[i]["url"]]
        if r["paper_arxiv"]:
            urls.append(f"https://arxiv.org/abs/{r['paper_arxiv']}")
        pages[r["name"]] = list(dict.fromkeys(d for u in urls for d in downloads(u)))
    return pages


def indexed() -> dict[str, list[dict]]:
    """Every page in every index, by release."""
    found: dict[str, list[dict]] = {}
    for path in sorted(CACHE.glob("????-??-??/index.json")):
        for entry in json.loads(path.read_text()):
            found.setdefault(entry["release"], []).extend(entry.get("pages", []))
    return found


def write_index(folder: Path, pages: dict[str, list[dict]]) -> None:
    """Add pages to the folder's index. What is already there stays, except failed tries."""
    path = folder / "index.json"
    index = json.loads(path.read_text()) if path.exists() else []
    entries = {entry["release"]: entry for entry in index}
    for release, new in pages.items():
        if release not in entries:
            entries[release] = {"release": release}
            index.append(entries[release])
        known = {page["url"]: page for page in entries[release].get("pages", [])}
        for page in new:
            if not known.get(page["url"], {}).get("file"):
                known[page["url"]] = page
        entries[release]["pages"] = list(known.values())
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(index, indent=1, ensure_ascii=False) + "\n")
    temporary.replace(path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Save the official pages of each model as text in cache/<date>/.")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--release", nargs="+", metavar="NAME", help="save these releases again, in today's folder")
    action.add_argument("--add", nargs="+", metavar=("NAME", "URL"), help="save extra pages opened for a release")
    action.add_argument("--check", action="store_true", help="only list what is missing")
    args = parser.parse_args()

    official, found = official_pages(), indexed()
    missing = [name for name in official if not any(page["file"] for page in found.get(name, []))]
    if args.check:
        failed = [f"{name}: {p['url']} ({p.get('error')})" for name, pages in found.items() for p in pages if not p["file"]]
        print(f"{len(official) - len(missing)} of {len(official)} releases have saved pages")
        print("\n".join([f"NO PAGES  {name}" for name in missing] + [f"NOT SAVED {line}" for line in failed]))
        sys.exit(1 if missing else 0)

    if args.add:
        name, *urls = args.add
        if not urls:
            parser.error("--add needs a release and at least one address")
        wanted = {name: list(dict.fromkeys(d for u in urls for d in downloads(u)))}
    else:
        wanted = {name: official.get(name, []) for name in args.release or missing}
    if unknown := [name for name in wanted if name not in official]:
        sys.exit("Not in data/releases.csv: " + ", ".join(unknown))
    if not wanted:
        print("Every release has saved pages.")
        return

    folder = CACHE / TODAY
    folder.mkdir(parents=True, exist_ok=True)
    saved = save_all(list(dict.fromkeys(u for urls in wanted.values() for u in urls)), folder)
    write_index(folder, {name: [saved[u] for u in urls] for name, urls in wanted.items()})
    for page in saved.values():
        if not page["file"]:
            print(f"NOT SAVED {page['url']} ({page['error']})")
    for name, urls in wanted.items():
        if not urls:
            print(f"NO PAGES  {name}: no address in the data files")
    print(f"{sum(bool(p['file']) for p in saved.values())} of {len(saved)} pages -> cache/{TODAY}/")


if __name__ == "__main__":
    main()
