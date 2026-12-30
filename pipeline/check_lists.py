"""Compare the curated lists of data/model-sources.csv with the site, to find what it misses.

Run from the repository root:  python3 -m pipeline.check_lists

Every row of kind "list" is downloaded in its machine-readable form and compared with
data/models.csv, releases.csv, aliases.csv, features.csv (pages opened) and news.js, and with
the list's previous snapshot. For each list it prints first the entries that are new since that
snapshot and not on the site, then how many older entries are not on the site (--all shows them).
Today's copy is saved in data/snapshots/<date>/lists/<id>.json.

An entry only points to a model or a paper: open the developer's page before using any value.
A list that cannot be read is reported as FAILED, keeps its previous snapshot, and makes the
command end with an error. "Nothing new" is printed only for a list that was read.

A new list on GitHub needs only its row in data/model-sources.csv: its README is read, with the
filter for broad lists. Add it to LISTS to read another file, or to turn the filter off.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import time
import urllib.error
import urllib.request

from .common import DATA, TODAY

SNAPSHOTS = DATA / "snapshots"
USER_AGENT = "Mozilla/5.0 (compatible; list-reader)"

# What "looks related to foundation or pretrained models" means, for the broad paper lists.
RELATED = re.compile(r"foundation|pre-?train|zero-?shot|tsfm|large time[- ]series model|general-purpose|universal"
                     r"|in-context|prior-data", re.I)
# README sections without models or papers, or that only repeat those of other sections.
SKIPPED_SECTIONS = re.compile(r"contents|catalog|contribut|citation|license|librar|code resource|builder series"
                              r"|pick by constraint|fine-tuning and post-training", re.I)


# --- Reading a list. Each reader returns entries made by entry(). ---

def entry(name: str, text: str, kind: str = "model", topic: str = "") -> dict:
    """One entry. text holds its links; topic is the list's own section or category."""
    links = [u.rstrip(".,;") for u in re.findall(r"https?://[^\s)>\]|\"]+", text)]
    return {"name": re.sub(r"[*`]", "", name).strip(" ."), "kind": kind, "topic": topic,
            "links": list(dict.fromkeys(links))}


def read_census(text: str) -> list[dict]:
    rows = csv.DictReader(io.StringIO(text))
    return [entry(r["Release"], r["Primary source"], topic=r["Category"]) for r in rows if r["Release"].strip()]


def read_papers_json(text: str) -> list[dict]:
    return [entry(p["title"], f"https://arxiv.org/abs/{p['arxiv_id']} {p.get('code_url') or ''}", "paper",
                  " ".join(p["categories"])) for p in json.loads(text)["papers"]]


def read_catalog_csv(text: str) -> list[dict]:
    return [entry(r["title"], r["paper_or_project_url"] + " " + r["related_links"], "paper", r["topic"])
            for r in csv.DictReader(io.StringIO(text))]


def read_sitemap(text: str) -> list[dict]:
    out = []
    for url in re.findall(r"<loc>\s*([^<\s]+)", text):
        if m := re.search(r"/models/[^/]+/([^/]+)$", url):
            out.append(entry(m[1], url))
        elif m := re.search(r"/blog/([^/]+)$", url):
            out.append(entry(m[1].replace("-", " "), url, "article"))
    if not {"model", "article"} <= {e["kind"] for e in out}:
        raise ValueError("the sitemap no longer has both /models/<org>/<name> and /blog/<title> addresses")
    return out


def read_readme(text: str, kind: str = "paper") -> list[dict]:
    """Bullets (with their indented lines) and table rows that hold a link."""
    blocks, section = [], ""
    for line in text.splitlines():
        if line.startswith("#"):
            section = line.strip("# ").strip()
        elif re.match(r"\s*([-*+]|\d+\.)\s|\s*\|", line):
            blocks.append([section, line])
        elif blocks and blocks[-1][0] == section and line.startswith("  "):
            blocks[-1][1] += "\n" + line
    out = []
    for section, block in blocks:
        block = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", block)
        if "http" not in block or SKIPPED_SECTIONS.search(section):
            continue
        links = re.findall(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", block)
        bold = re.match(r"\s*[-*+]\s+\*\*(.+?)\*\*", block)
        cell = block.strip().strip("|").split("|")[0] if block.lstrip().startswith("|") else ""
        if bold or cell:
            out.append(entry(re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", bold[1] if bold else cell), block, kind, section))
        # A family in one bullet: its weights are also entries, so that a new size or version shows.
        weights = [u for u in dict.fromkeys(re.findall(r"https?://huggingface\.co/[^\s)>\]|\"]+", block)) if repos([u])]
        if len(weights) > 1:
            out += [entry(u.rstrip("/").split("/")[-1], u, kind, section) for u in weights]
        elif not (bold or cell):
            out += [entry(label, u, kind, section) for label, u in links]
    return out


def read_model_readme(text: str) -> list[dict]:
    return read_readme(text, "model")


def raw(repo: str, path: str = "README.md") -> str:
    return f"https://raw.githubusercontent.com/{repo}/HEAD/{path}"


# id in data/model-sources.csv -> address of the machine-readable form, reader, broad (filter it).
LISTS = {
    "tsfm-census": ("https://docs.google.com/spreadsheets/d/10_F1xMLoA2WRsx2aGcH_i4p5ARK2w_0KK8cfqfAZzlI"
                    "/export?format=csv&gid=0", read_census, False),
    "awesome-tsfm-lihuirui": (raw("lihuirui/awesome-time-series-foundation-models", "data/papers.json"),
                              read_papers_json, True),
    "awesome-tsm-ancs21": (raw("ancs21/awesome-time-series-models"), read_model_readme, False),
    "awesome-tsfm-serennity007": (raw("Serennity007/awesome-time-series-foundation-models"), read_model_readme, False),
    "awesome-tsa-tongji": (raw("TongjiFinLab/awesome-time-series-analysis", "docs/catalog.csv"), read_catalog_csv, True),
    "tsfm-ai": ("https://tsfm.ai/sitemap.xml", read_sitemap, False),
}


def download(url: str) -> str:
    """Not cached: a second run on the same day reads the list again."""
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": USER_AGENT}), timeout=60) as r:
                return r.read().decode("utf-8")
        except (urllib.error.URLError, TimeoutError) as e:
            permanent = isinstance(e, urllib.error.HTTPError) and e.code not in (429, 500, 502, 503, 504)
            if permanent or attempt == 2:
                raise
            time.sleep(5 * (attempt + 1))


def read_list(row: dict) -> tuple[list[dict], bool]:
    """The entries of one list, and whether the filter for broad lists applies to it."""
    if row["id"] in LISTS:
        url, reader, broad = LISTS[row["id"]]
    elif m := re.match(r"https://github\.com/([\w.-]+/[\w.-]+)", row["url"]):
        url, reader, broad = raw(m[1]), read_readme, True
    else:
        raise ValueError("no reader for this list: add it to LISTS in pipeline/check_lists.py")
    entries = list({(e["name"], *e["links"]): e for e in reader(download(url))}.values())
    if not entries:
        raise ValueError("downloaded, but no entry was found: the format has probably changed")
    for e in entries:
        e["related"] = not broad or bool(RELATED.search(e["name"] + " " + e["topic"]))
    if not any(e["related"] for e in entries):
        raise ValueError(f"{len(entries)} entries read, but none passes the filter: the format has probably changed")
    return entries, broad


# --- Comparing entries. ---

def norm(name: str) -> str:
    """'TimesFM 3.0' and 'timesfm-3' -> 'timesfm3'."""
    return re.sub(r"[^a-z0-9+]", "", re.sub(r"\.0(?!\d)", "", name.lower()))


def names(name: str) -> set[str]:
    """The names an entry may use: the text before ':', without or inside parentheses, around ' / '."""
    head = name.split(": ")[0]
    parts = [name, head, re.sub(r"\([^)]*\)", "", head), *re.findall(r"\(([^)]*)\)", head)]
    return {norm(p) for part in parts for p in [part, *part.split(" / ")]} - {""}


def arxiv_ids(links: list[str]) -> set[str]:
    return {m[1] for u in links if (m := re.search(r"(?:arxiv\.org/\w+|huggingface\.co/papers|alphaxiv\.org/\w+)/(\d{4}\.\d{4,5})", u))}


def repos(links: list[str], host: str = "huggingface.co") -> set[str]:
    """Hugging Face model repositories, or GitHub repositories, as 'owner/name' in lowercase."""
    found = (re.search(re.escape(host) + r"/(?!(?:spaces|datasets|papers|collections|blog|docs|models)/)"
                       r"([\w.-]+/[\w.-]+)", u) for u in links)
    return {re.sub(r"\.git$", "", m[1].lower()) for m in found if m}


class Site:
    """What the site already has: each name, paper and repository, with the release that uses it."""

    def __init__(self):
        def rows(file: str) -> list[dict]:
            return list(csv.DictReader(open(DATA / file)))

        self.names, self.papers, self.weights, self.code, self.families, self.papers_of = {}, {}, {}, {}, {}, {}
        releases = rows("releases.csv")
        release_of = {i: r["name"] for r in releases for i in r["model_ids"].split()}
        for r in releases:
            self.add(r["name"], r["name"], [f"https://arxiv.org/abs/{r['paper_arxiv']}"] if r["paper_arxiv"] else [])
        for m in rows("models.csv"):
            links = [m["url"]] + ([f"https://huggingface.co/{m['weights']}"] if m["weights"] else [])
            label = release_of.get(m["model_id"], m["name"])
            if m["family"]:
                self.families.setdefault(norm(m["family"]), m["family"])
            for name in [m["name"], m["model_id"], *(repo.split("/")[1] for repo in repos(links))]:
                self.add(name, label, links)
        for f in rows("features.csv"):
            self.add(f["release"], f["release"], f["sources"].split())
        for a in rows("aliases.csv"):
            self.add(a["name"], release_of.get(a["model_id"], a["model_id"]) or f"{a['name']} (reviewed, left out)", [])
        news = (DATA / "news.js").read_text()
        for item in json.loads(news[news.index("= {") + 2:].rstrip().rstrip(";"))["items"]:
            self.add(item["title"], "a News item", [item["url"]])

    def add(self, name: str, label: str, links: list[str]) -> None:
        self.names.setdefault(norm(name), label)
        self.papers_of.setdefault(label, set()).update(arxiv_ids(links))
        for index, keys in ((self.papers, arxiv_ids(links)), (self.weights, repos(links)),
                            (self.code, repos(links, "github.com"))):
            for key in keys:
                index.setdefault(key, label)

    def find(self, e: dict) -> tuple[str, str]:
        """("yes" | "check" | "no", why). "check": something matches, but it may be another model or version."""
        papers, weights = arxiv_ids(e["links"]), repos(e["links"])
        by_paper = next((self.papers[p] for p in papers if p in self.papers), None)
        by_weights = next((self.weights[w] for w in weights if w in self.weights), None)
        by_name = next((self.names[n] for n in names(e["name"]) if n in self.names), None)
        if by_weights or (by_paper and e["kind"] == "paper"):
            return "yes", by_weights or by_paper
        if by_name:
            if papers and self.papers_of.get(by_name) and not papers & self.papers_of[by_name]:
                return "check", f"same name as {by_name}, but another paper"
            return ("check", f"same name as {by_name}, but other weights") if weights else ("yes", by_name)
        if by_paper:
            return "check", f"same paper as {by_paper}"
        if by_code := next((self.code[c] for c in repos(e["links"], "github.com") if c in self.code), None):
            return "check", f"same code repository as {by_code}"
        if by_family := next((self.families[n] for n in names(e["name"]) if n in self.families), None):
            return "check", f"same name as the {by_family} family"
        return "no", ""


def previous(list_id: str) -> dict | None:
    """The latest snapshot from before today, however old."""
    files = sorted(p for p in SNAPSHOTS.glob(f"*/lists/{list_id}.json") if p.parts[-3] < TODAY)
    return json.loads(files[-1].read_text()) if files else None


def show(title: str, found: list[tuple[dict, str]]) -> None:
    print(f"  {title}: {len(found)}")
    for e, why in found:
        print(f"    - {e['name']}{f' [{why}]' if why else ''}  {' '.join(e['links'][:3])}")


def check(row: dict, site: Site, show_all: bool) -> None:
    entries, broad = read_list(row)
    before = previous(row["id"])
    if before and len(entries) < len(before["entries"]) / 2:
        raise ValueError(f"only {len(entries)} entries, against {len(before['entries'])} on {before['retrieved']}: "
                         "the format has probably changed")
    path = SNAPSHOTS / TODAY / "lists" / f"{row['id']}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"list": row["id"], "retrieved": TODAY, "source_url": row["url"], "entries": entries},
                               indent=1, ensure_ascii=False) + "\n")

    related = [e for e in entries if e["related"]]
    print(f"  {len(entries)} entries read. " + (
        f"FILTER applied: {len(related)} look related to foundation or pretrained models, {len(entries) - len(related)} "
        "are not compared." if broad else "No filter."))
    old_names = {norm(e["name"]) for e in before["entries"]} if before else set()
    old_weights = {w for e in before["entries"] for w in repos(e["links"])} if before else set()

    def is_new(e: dict) -> bool:
        return bool(before) and (norm(e["name"]) not in old_names or bool(repos(e["links"]) - old_weights))

    new = {"yes": [], "check": [], "no": []}
    old = {"yes": [], "check": [], "no": []}
    for e in related:
        if e["kind"] != "article":
            status, why = site.find(e)
            (new if is_new(e) else old)[status].append((e, why))
    articles = [(e, "") for e in related if e["kind"] == "article"]
    if before:
        since = f"New since {before['retrieved']}"
        show(f"{since}, not on the site", new["no"])
        show(f"{since}, maybe another model or version of one on the site", new["check"])
        print(f"  {since}, already on the site: {len(new['yes'])}")
        if articles:
            show(f"{since}, articles", [a for a in articles if is_new(a[0])])
        if broad:
            dropped = [(e, "") for e in entries if not e["related"] and is_new(e)]
            title = f"{since}, left out by the filter"
            show(title, dropped) if show_all else print(f"  {title}: {len(dropped)}")
    else:
        print("  BASELINE: no earlier snapshot, so nothing can be called new yet.")
    for title, found in (("Older, not on the site", old["no"]),
                         ("Older, maybe another model or version of one on the site", old["check"])):
        show(title, found) if show_all else print(f"  {title}: {len(found)}")
    print(f"  Older, on the site: {len(old['yes'])}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Compare the curated lists with the site.")
    ap.add_argument("--all", action="store_true", help="also show the older entries that are not on the site")
    ap.add_argument("--only", help="comma-separated list ids")
    args = ap.parse_args()
    rows = [r for r in csv.DictReader(open(DATA / "model-sources.csv")) if r["kind"] == "list"]
    if args.only:
        wanted = set(args.only.split(","))
        if unknown := wanted - {r["id"] for r in rows}:
            sys.exit(f"not in data/model-sources.csv: {', '.join(sorted(unknown))}")
        rows = [r for r in rows if r["id"] in wanted]
    site, failed = Site(), []
    for row in rows:
        print(f"\n{row['name']} ({row['id']})\n  {row['url']}")
        try:
            check(row, site, args.all)
        except Exception as e:  # one list must not stop the others
            failed.append(row["id"])
            print(f"  FAILED, NOT CHECKED: {type(e).__name__}: {e}")
    print(f"\nLists read: {len(rows) - len(failed)} of {len(rows)}.")
    if failed:
        sys.stdout.flush()
        sys.exit(f"NOT CHECKED: {', '.join(failed)}. Nothing is known about new entries there: "
                 "fix the reader or open the list by hand.")


if __name__ == "__main__":
    main()
