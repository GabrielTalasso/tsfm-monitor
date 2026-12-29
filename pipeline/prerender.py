"""Write the site's data into the HTML pages, so that it can be read without JavaScript.

Run from the repository root:  python3 -m pipeline.prerender
Run it after every change to data/leaderboard.js, data/timeline.js or data/news.js.

Most AI crawlers (ChatGPT, Claude, Perplexity) do not run JavaScript, so they only see
what is in the HTML file. This script fills the parts of each page between
<!-- prerender:NAME --> and <!-- /prerender:NAME --> with the same content that the
page's JavaScript draws. In a browser, the JavaScript then replaces it. Keep the markup
here in step with assets/js/home.js, leaderboard.js, model-cards.js and news.js.

It also writes the search and sharing tags in each <head>, robots.txt and, once
SITE_URL is set, sitemap.xml. Do not edit the text between the markers by hand.
"""
from __future__ import annotations

import json
import re
from html import escape, unescape

from .common import DATA, ROOT

# The public address of the site (GitHub Pages, set on 2026-12-29).
# If it is empty, the pages get no canonical address and there is no sitemap.
SITE_URL = "https://gabrieltalasso.github.io/tsfm-monitor"

SITE_NAME = "TSFM Monitor"
MAINTAINER = {
    "@type": "Person",
    "name": "Gabriel Talasso",
    "url": "https://gabrieltalasso.github.io/",
    "sameAs": ["https://www.linkedin.com/in/gabriel-ukstin-talasso/"],
}
PAGES = ["index", "timeline", "leaderboard", "news", "about"]

# Keep in step with the JavaScript files.
HOME_PER_TASK = 5
HOME_RELEASES = 6
LEADERBOARD_ROWS = 15
TIMELINE_CARDS = 10
NEWS_LABELS = {"model": "Model", "paper": "Paper", "benchmark": "Benchmark", "dataset": "Dataset",
               "leaderboard": "Leaderboard"}


def load(name: str) -> dict:
    """Read a data/*.js file: comments, then `window.NAME = {...};`."""
    text = (DATA / name).read_text()
    start = re.search(r"^window\.\w+ = ", text, re.M).end()
    return json.JSONDecoder().raw_decode(text, start)[0]


def name_key(name: str) -> list:
    """Order names as the browser does: spaces, punctuation, numbers by value, letters."""
    punctuation = " _-,;:!?.'\"()[]{}@*/\\&#%`^+<=>|~$"
    key = []
    for token in re.findall(r"\d+|\D", name):
        if token.isdigit():
            key.append((1, int(token), ""))
        elif token in punctuation:
            key.append((0, punctuation.index(token), ""))
        else:
            key.append((2, 0, token.lower()))
    return key


def newest_first(models: list[dict]) -> list[dict]:
    return sorted(sorted(models, key=lambda m: name_key(m["name"])), key=lambda m: m["date"], reverse=True)


def link(url: str | None, text: str, attributes: str = "") -> str:
    return f'<a href="{escape(url)}"{attributes}>{escape(text)}</a>' if url else escape(text)


def missing(label: str, mark: str = "–") -> str:
    return (f'<span class="muted"><span aria-hidden="true">{mark}</span>'
            f'<span class="visually-hidden">{label}</span></span>')


def time_tag(date: str) -> str:
    return f'<time datetime="{date}">{date}</time>'


def rank_of(model: dict, models: list[dict], view: str) -> int | None:
    """Equal scores share a rank. A model without a score has no rank."""
    score = model["scores"][view]
    if score is None:
        return None
    return 1 + sum(m["scores"][view] is not None and m["scores"][view] > score for m in models)


def source_count(model: dict, view: str) -> int:
    if view == "overall":
        return len({s for task in model["sources"].values() for s in task})
    return len(model["sources"].get(view, []))


# Home page


def home_timeline(timeline: dict) -> str:
    """Every model as a plain list. Browsers with JavaScript show the chart instead."""
    items = []
    for m in newest_first(timeline["models"]):
        organization = f' · {escape(m["organization"])}' if m["organization"] else ""
        items.append(f'<li>{link(m["url"], m["name"])} ({time_tag(m["date"])}{organization}): '
                     f'{escape(m["purpose"])}</li>')
    return '<ul class="static-only">\n' + "\n".join(items) + "\n</ul>"


def home_releases(timeline: dict) -> str:
    items = []
    for m in newest_first(timeline["models"])[:HOME_RELEASES]:
        organization = f' · {escape(m["organization"])}' if m["organization"] else ""
        unlisted = " · not on the leaderboard" if m["on_leaderboard"] is False else ""
        items.append(f'<li><p class="release-name">{link(m["url"], m["name"])}</p>'
                     f'<p class="release-meta">{time_tag(m["date"])}{organization}{unlisted}</p>'
                     f'<p>{escape(m["purpose"])}</p></li>')
    return "\n".join(items)


def home_leaderboard(board: dict) -> str:
    tables = []
    for view in [{"id": "overall", "name": "Overall"}, *board["tasks"]]:
        ranked = [(rank_of(m, board["models"], view["id"]), m) for m in board["models"]]
        top = sorted(((r, m) for r, m in ranked if r is not None and r <= HOME_PER_TASK),
                     key=lambda x: (x[0], name_key(x[1]["name"])))
        rows = [f'<tr><td class="number">{r}</td><th scope="row">{link(m["url"], m["name"])}</th>'
                f'<td class="number">{m["scores"][view["id"]]:.1f}</td>'
                f'<td class="number">{source_count(m, view["id"])}</td></tr>' for r, m in top]
        tables.append(
            f'<div class="table-scroll"><table><caption><a class="heading-link" href="leaderboard.html#{view["id"]}">'
            f'{view["name"]} <span aria-hidden="true">→</span></a></caption>'
            '<thead><tr><th scope="col" class="number">Rank</th><th scope="col">Model</th>'
            '<th scope="col" class="number">Score</th><th scope="col" class="number">Sources</th></tr></thead>\n<tbody>'
            + ("\n".join(rows) or '<tr><td colspan="4">No ranked models yet.</td></tr>')
            + "</tbody></table></div>")
    return "\n".join(tables)


# Timeline page


def timeline_cards(timeline: dict) -> str:
    cards = []
    for i, m in enumerate(newest_first(timeline["models"])):
        listed = m["on_leaderboard"] is not False
        classes = "model-card" + ("" if listed else " is-unlisted") + (" static-extra" if i >= TIMELINE_CARDS else "")
        name = escape(m["name"])
        paper = (f'<li>{link(m["links"]["paper"], "Paper", f""" aria-label="Paper for {name}" """.rstrip())}</li>'
                 if m["links"].get("paper") else "")
        where = ('<li class=""><a href="leaderboard.html">On the leaderboard</a></li>' if listed
                 else '<li class="muted">Not on the leaderboard</li>')
        cards.append(
            f'<li class="{classes}"><p class="model-card-meta">{time_tag(m["date"])}</p>'
            f'<h3 class="model-card-name" title="{name}">{link(m["url"], m["name"])}</h3>'
            f'<p class="model-card-org">{escape(m["organization"] or "Organization not stated")}</p>'
            f'<p class="model-card-purpose">{escape(m["purpose"])}</p>'
            f'<ul class="model-card-links">{paper}{where}</ul></li>')
    return "\n".join(cards)


# Leaderboard page: the Overall view, which also holds every task score, then the full
# ranking of each task. Browsers with JavaScript show the task views instead of the latter.

WEIGHTS = {True: '<span><span aria-hidden="true">√</span><span class="visually-hidden">Yes</span></span>',
           False: '<span class="visually-hidden">No</span>', None: missing("Not verified", "?")}


def leaderboard_table(board: dict) -> str:
    views = [("overall", "Overall"), *((t["id"], t["name"]) for t in board["tasks"])]
    head = ('<th scope="col" class="number" aria-sort="ascending"><span aria-hidden="true">▲&nbsp;</span>Rank</th>'
            '<th scope="col" class="sticky">Model<span aria-hidden="true">&nbsp;&nbsp;</span></th>'
            '<th scope="col">Organization<span aria-hidden="true">&nbsp;&nbsp;</span></th>'
            '<th scope="col" class="center">Open weights<span aria-hidden="true">&nbsp;&nbsp;</span></th>')
    for name in [*(name for _, name in views), "Sources"]:
        head += f'<th scope="col" class="number"><span aria-hidden="true">&nbsp;&nbsp;</span>{name}</th>'

    ranked = [(rank_of(m, board["models"], "overall"), m) for m in board["models"]]
    ranked.sort(key=lambda x: (x[0] is None, x[0] or 0, name_key(x[1]["name"])))
    rows = []
    for i, (rank, m) in enumerate(ranked):
        scores = "".join(
            f'<td class="number">{missing("No result") if m["scores"][v] is None else format(m["scores"][v], ".1f")}</td>'
            for v, _ in views)
        rows.append(
            f'<tr{" class=" + chr(34) + "static-extra" + chr(34) if i >= LEADERBOARD_ROWS else ""}>'
            f'<td class="number">{rank or missing("Not ranked")}</td>'
            f'<th scope="row" class="sticky">{link(m["url"], m["name"])}</th><td>{escape(m["organization"])}</td>'
            f'<td class="center">{WEIGHTS[m["open_weights"]]}</td>{scores}'
            f'<td class="number">{source_count(m, "overall")}</td></tr>')
    return f"<thead><tr>{head}</tr></thead>\n<tbody>\n" + "\n".join(rows) + "\n</tbody>"


def leaderboard_tasks(board: dict) -> str:
    """One section per task, with every model ranked in it, in the order of the task view."""
    sections = []
    for task in board["tasks"]:
        view = task["id"]
        ranked = [(rank_of(m, board["models"], view), m) for m in board["models"] if m["scores"][view] is not None]
        ranked.sort(key=lambda x: (x[0], name_key(x[1]["name"])))
        rows = "\n".join(
            f'<tr><td class="number">{rank}</td><th scope="row">{link(m["url"], m["name"])}</th>'
            f'<td>{escape(m["organization"])}</td><td class="center">{WEIGHTS[m["open_weights"]]}</td>'
            f'<td class="number">{m["scores"][view]:.1f}</td><td class="number">{source_count(m, view)}</td></tr>'
            for rank, m in ranked)
        sections.append(
            f'<section id="{view}" class="panel is-wide static-only" aria-labelledby="{view}-heading">\n'
            f'<h2 id="{view}-heading">{escape(task["name"])} ranking</h2>\n<div class="panel-body">\n'
            f'<p>{escape(task["description"])}</p>\n<div class="table-scroll"><table aria-labelledby="{view}-heading">'
            '<thead><tr><th scope="col" class="number">Rank</th><th scope="col">Model</th><th scope="col">Organization</th>'
            f'<th scope="col" class="center">Open weights</th><th scope="col" class="number">{escape(task["name"])}</th>'
            f'<th scope="col" class="number">Sources</th></tr></thead>\n<tbody>\n{rows}\n</tbody></table></div>\n</div>\n</section>')
    return "\n".join(sections)


def leaderboard_sources(board: dict) -> str:
    names = {t["id"]: t["name"] for t in board["tasks"]}
    return "\n".join(
        f'<tr><th scope="row">{link(s["url"], s["name"])}</th><td class="wrap">{escape(s["maintainer"])}</td><td>{", ".join(names[t] for t in s["tasks"])}</td>'
        f'<td>{s["retrieved"] or missing("Unknown")}</td></tr>' for s in board["sources"])


# News page


def news_cards(news: dict) -> str:
    items = [i for i in news["items"] if i["type"] in NEWS_LABELS]
    items = sorted(sorted(items, key=lambda i: name_key(i["title"])), key=lambda i: i["date"], reverse=True)
    # The empty icon keeps the place of the one that news.js draws.
    return "\n".join(
        '<li class="news-card"><p class="news-meta">'
        '<svg class="news-icon" viewBox="0 0 11 11" aria-hidden="true" focusable="false"></svg>'
        f'<span class="news-type">{NEWS_LABELS[i["type"]]}</span>{time_tag(i["date"])}</p>'
        f'<h3 class="news-title">{link(i["url"], i["title"], f""" title="{escape(i["title"])}" """.rstrip())}</h3>'
        f'<p class="news-description">{escape(i["description"])}</p></li>' for i in items)


# Head tags, robots.txt and the sitemap


def page_url(page: str) -> str:
    return f"{SITE_URL.rstrip('/')}/{'' if page == 'index' else page + '.html'}"


def last_change(html: str) -> str:
    """The version tag of the page's files (?v=YYYY-MM-DD) is the date of its last change."""
    return max(re.findall(r"\?v=(\d{4}-\d{2}-\d{2})", html))


def head_tags(page: str, html: str) -> str:
    title = unescape(re.search(r"<title>(.*?)</title>", html, re.S)[1])
    description = unescape(re.search(r'<meta name="description" content="(.*?)">', html, re.S)[1])
    tags = [f'<link rel="canonical" href="{escape(page_url(page))}">'] if SITE_URL else []
    properties = {"og:type": "website", "og:site_name": SITE_NAME, "og:title": title, "og:description": description}
    if SITE_URL:
        properties["og:url"] = page_url(page)
    tags += [f'<meta property="{k}" content="{escape(v)}">' for k, v in properties.items()]
    tags.append('<meta name="twitter:card" content="summary">')

    site = {"@type": "WebSite", "name": SITE_NAME, "alternateName": "Time Series Foundation Models Monitor",
            "inLanguage": "en", "author": MAINTAINER}
    if SITE_URL:
        site["url"] = page_url("index")
    if page == "index":
        data = {"@context": "https://schema.org", **site, "description": description}
    else:
        kind = {"about": "AboutPage", "news": "CollectionPage", "timeline": "CollectionPage"}.get(page, "WebPage")
        data = {"@context": "https://schema.org", "@type": kind, "name": title, "description": description,
                "inLanguage": "en", "dateModified": last_change(html), "isPartOf": site}
        if SITE_URL:
            data["url"] = page_url(page)
    text = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    tags.append(f'<script type="application/ld+json">{text}</script>')
    return "\n".join(tags)


def fill(html: str, name: str, content: str) -> str:
    pattern = re.compile(rf"(<!-- prerender:{name} -->).*?(<!-- /prerender:{name} -->)", re.S)
    if len(pattern.findall(html)) != 1:
        raise SystemExit(f"Expected one pair of prerender:{name} markers.")
    edge = "\n" if content.startswith("<") else ""  # A plain value stays inside its sentence.
    return pattern.sub(lambda m: f"{m[1]}{edge}{content}{edge}{m[2]}", html)


def main() -> None:
    board, timeline, news = load("leaderboard.js"), load("timeline.js"), load("news.js")
    blocks = {
        "index": {"timeline": home_timeline(timeline), "releases": home_releases(timeline),
                  "leaderboard": home_leaderboard(board)},
        "timeline": {"cards": timeline_cards(timeline), "count": str(len(timeline["models"]))},
        "leaderboard": {"table": leaderboard_table(board), "tasks": leaderboard_tasks(board),
                        "sources": leaderboard_sources(board)},
        "news": {"news": news_cards(news)},
        "about": {},
    }
    # One date for the whole site, shown in every footer: the latest change of any page.
    updated = max(last_change((ROOT / f"{page}.html").read_text()) for page in PAGES)
    changes = {}
    for page in PAGES:
        path = ROOT / f"{page}.html"
        html = path.read_text()
        for name, content in {"head": head_tags(page, html), "updated": f"Last updated {time_tag(updated)}.",
                              **blocks[page]}.items():
            html = fill(html, name, content)
        path.write_text(html)
        changes[page] = last_change(html)

    robots = "# Every crawler is welcome, including those of AI search and AI training.\nUser-agent: *\nAllow: /\n"
    sitemap = ROOT / "sitemap.xml"
    if SITE_URL:
        robots += f"\nSitemap: {page_url('index')}sitemap.xml\n"
        urls = "".join(f"  <url><loc>{escape(page_url(p))}</loc><lastmod>{d}</lastmod></url>\n"
                       for p, d in changes.items())
        sitemap.write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                           f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n')
    else:
        print("SITE_URL is empty: no canonical addresses and no sitemap.xml.")
    (ROOT / "robots.txt").write_text(robots)
    print(f"{len(timeline['models'])} timeline models, {len(board['models'])} leaderboard models, "
          f"{len(news['items'])} news items -> {len(PAGES)} pages, robots.txt")


if __name__ == "__main__":
    main()
