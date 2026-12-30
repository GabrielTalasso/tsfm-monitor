"""Write the site's data into the HTML pages, so that it can be read without JavaScript.

Run from the repository root:  python3 -m pipeline.prerender
Run it after every change to data/leaderboard.js, data/timeline.js, data/features.js,
data/news.js or data/i18n/*.js. With a language code (python3 -m pipeline.prerender pt), it writes only
the pages of that language, and not robots.txt or sitemap.xml.

Most AI crawlers (ChatGPT, Claude, Perplexity) do not run JavaScript, so they only see
what is in the HTML file. This script fills the parts of each page between
<!-- prerender:NAME --> and <!-- /prerender:NAME --> with the same content that the
page's JavaScript draws. In a browser, the JavaScript then replaces it. Keep the markup
here in step with assets/js/home.js, leaderboard.js, model-cards.js, models.js and news.js.

The English pages are in the repository root and the others in one folder per language
(pt/, es/). Texts that come from the data or the scripts are translated by
data/i18n/<language>.js, whose keys are the English texts. A text without a translation
stays in English, and this script lists it.

It also writes the language links in each header, the search and sharing tags in each <head>, robots.txt and, once
SITE_URL is set, sitemap.xml. Do not edit the text between the markers by hand.
"""
from __future__ import annotations

import json
import math
import re
import sys
from html import escape, unescape

from .common import DATA, ROOT

# Folder of each language's pages -> language tag and name. English is in the root.
LANGUAGES = {"en": ("en", "English"), "pt": ("pt-BR", "Português"), "es": ("es", "Español")}

# The public address of the site (own domain on GitHub Pages, set on 2026-12-30).
# If it is empty, the pages get no canonical address and there is no sitemap.
SITE_URL = "https://tsfm-monitor.com"

SITE_NAME = "TSFM Monitor"
# Shown next to a shared link on social networks; the same picture, in English, for every page.
SHARE_IMAGE = "assets/icons/share.png"
SHARE_IMAGE_SIZE = (1200, 630)
SHARE_IMAGE_TEXT = "Time Series Foundation Models Monitor: releases, performance, weights and news"
MAINTAINER = {
    "@type": "Person",
    "name": "Gabriel Talasso",
    "url": "https://gabrieltalasso.github.io/",
    "sameAs": ["https://www.linkedin.com/in/gabriel-ukstin-talasso/"],
}
PAGES = ["index", "timeline", "leaderboard", "models", "news", "about"]

# Keep in step with the JavaScript files.
HOME_PER_TASK = 5
HOME_RELEASES = 6
LEADERBOARD_ROWS = 15
MODEL_ROWS = 15
TIMELINE_CARDS = 10
NEWS_LABELS = {"model": "Model", "paper": "Paper", "benchmark": "Benchmark", "dataset": "Dataset",
               "leaderboard": "Leaderboard"}

# The language being written, its translations and the texts that have none. Set by main().
language = "en"
translations: dict[str, str] = {}
untranslated: dict[str, None] = {}


def t(text: str, **values: object) -> str:
    """The text in the language being written, as t() in assets/js/common.js."""
    if language != "en" and not translations.get(text):
        untranslated[text] = None
    text = translations.get(text) or text
    for name, value in values.items():
        text = text.replace(f"{{{name}}}", str(value))
    return text


def t_name(name: str) -> str:
    """An organization. Most are plain names, so one without a translation is not listed."""
    return translations.get(name) or name


def script_texts() -> list[str]:
    """Every literal text that the page scripts pass to t(), and the theme button."""
    texts = ["Dark mode", "Organization not stated"]
    for path in sorted((ROOT / "assets" / "js").glob("*.js")):
        texts += [json.loads(s) for s in re.findall(r'\bt\(("(?:[^"\\]|\\.)*")', path.read_text())]
    return texts


def format_score(value: float) -> str:
    return f"{value:.1f}".replace(".", "." if language == "en" else ",")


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
        organization = f' · {escape(t_name(m["organization"]))}' if m["organization"] else ""
        items.append(f'<li>{link(m["url"], m["name"])} ({time_tag(m["date"])}{organization}): '
                     f'{escape(t(m["purpose"]))}</li>')
    return '<ul class="static-only">\n' + "\n".join(items) + "\n</ul>"


def home_releases(timeline: dict) -> str:
    items = []
    for m in newest_first(timeline["models"])[:HOME_RELEASES]:
        organization = f' · {escape(t_name(m["organization"]))}' if m["organization"] else ""
        unlisted = f" · {escape(t('not on the leaderboard'))}" if m["on_leaderboard"] is False else ""
        items.append(f'<li><p class="release-name">{link(m["url"], m["name"])}</p>'
                     f'<p class="release-meta">{time_tag(m["date"])}{organization}{unlisted}</p>'
                     f'<p>{escape(t(m["purpose"]))}</p></li>')
    return "\n".join(items)


def home_leaderboard(board: dict) -> str:
    tables = []
    for view in [{"id": "overall", "name": "Overall"}, *board["tasks"]]:
        ranked = [(rank_of(m, board["models"], view["id"]), m) for m in board["models"]]
        top = sorted(((r, m) for r, m in ranked if r is not None and r <= HOME_PER_TASK),
                     key=lambda x: (x[0], name_key(x[1]["name"])))
        rows = [f'<tr><td class="number">{r}</td><th scope="row">{link(m["url"], m["name"])}</th>'
                f'<td class="number">{format_score(m["scores"][view["id"]])}</td>'
                f'<td class="number">{source_count(m, view["id"])}</td></tr>' for r, m in top]
        tables.append(
            f'<div class="table-scroll"><table><caption><a class="heading-link" href="leaderboard.html#{view["id"]}">'
            f'{escape(t(view["name"]))} <span aria-hidden="true">→</span></a></caption>'
            f'<thead><tr><th scope="col" class="number">{t("Rank")}</th><th scope="col">{t("Model")}</th>'
            f'<th scope="col" class="number">{t("Score")}</th><th scope="col" class="number">{t("Sources")}</th></tr></thead>\n<tbody>'
            + ("\n".join(rows) or f'<tr><td colspan="4">{t("No ranked models yet.")}</td></tr>')
            + "</tbody></table></div>")
    return "\n".join(tables)


# Timeline page


def timeline_cards(timeline: dict) -> str:
    cards = []
    for i, m in enumerate(newest_first(timeline["models"])):
        listed = m["on_leaderboard"] is not False
        classes = "model-card" + ("" if listed else " is-unlisted") + (" static-extra" if i >= TIMELINE_CARDS else "")
        name = escape(m["name"])
        label = escape(t("Paper for {name}", name=m["name"]))
        paper = (f'<li>{link(m["links"]["paper"], t("Paper"), f""" aria-label="{label}" """.rstrip())}</li>'
                 if m["links"].get("paper") else "")
        where = (f'<li class=""><a href="leaderboard.html">{t("On the leaderboard")}</a></li>' if listed
                 else f'<li class="muted">{t("Not on the leaderboard")}</li>')
        cards.append(
            f'<li class="{classes}"><p class="model-card-meta">{time_tag(m["date"])}</p>'
            f'<h3 class="model-card-name" title="{name}">{link(m["url"], m["name"])}</h3>'
            f'<p class="model-card-org">{escape(t_name(m["organization"]) if m["organization"] else t("Organization not stated"))}</p>'
            f'<p class="model-card-purpose">{escape(t(m["purpose"]))}</p>'
            f'<ul class="model-card-links">{paper}{where}</ul></li>')
    return "\n".join(cards)


# Leaderboard page: the Overall view, which also holds every task score, then the full
# ranking of each task. Browsers with JavaScript show the task views instead of the latter.

def weights(value: bool | None) -> str:
    if value is None:
        return missing(t("Not verified"), "?")
    if value:
        return f'<span><span aria-hidden="true">√</span><span class="visually-hidden">{t("Yes")}</span></span>'
    return f'<span class="visually-hidden">{t("No")}</span>'


def leaderboard_table(board: dict) -> str:
    views = [("overall", t("Overall")), *((task["id"], t(task["name"])) for task in board["tasks"])]
    head = (f'<th scope="col" class="number" aria-sort="ascending"><span aria-hidden="true">▲&nbsp;</span>{t("Rank")}</th>'
            f'<th scope="col" class="sticky">{t("Model")}<span aria-hidden="true">&nbsp;&nbsp;</span></th>'
            f'<th scope="col">{t("Organization")}<span aria-hidden="true">&nbsp;&nbsp;</span></th>'
            f'<th scope="col" class="center">{t("Open weights")}<span aria-hidden="true">&nbsp;&nbsp;</span></th>')
    for name in [*(name for _, name in views), t("Sources")]:
        head += f'<th scope="col" class="number"><span aria-hidden="true">&nbsp;&nbsp;</span>{name}</th>'

    ranked = [(rank_of(m, board["models"], "overall"), m) for m in board["models"]]
    ranked.sort(key=lambda x: (x[0] is None, x[0] or 0, name_key(x[1]["name"])))
    rows = []
    for i, (rank, m) in enumerate(ranked):
        scores = "".join(
            f'<td class="number">{missing(t("No result")) if m["scores"][v] is None else format_score(m["scores"][v])}</td>'
            for v, _ in views)
        rows.append(
            f'<tr{" class=" + chr(34) + "static-extra" + chr(34) if i >= LEADERBOARD_ROWS else ""}>'
            f'<td class="number">{rank or missing(t("Not ranked"))}</td>'
            f'<th scope="row" class="sticky">{link(m["url"], m["name"])}</th><td>{escape(t_name(m["organization"]))}</td>'
            f'<td class="center">{weights(m["open_weights"])}</td>{scores}'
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
            f'<td>{escape(t_name(m["organization"]))}</td><td class="center">{weights(m["open_weights"])}</td>'
            f'<td class="number">{format_score(m["scores"][view])}</td><td class="number">{source_count(m, view)}</td></tr>'
            for rank, m in ranked)
        sections.append(
            f'<section id="{view}" class="panel is-wide static-only" aria-labelledby="{view}-heading">\n'
            f'<h2 id="{view}-heading">{escape(t("{task} ranking", task=t(task["name"])))}</h2>\n<div class="panel-body">\n'
            f'<p>{escape(t(task["description"]))}</p>\n<div class="table-scroll"><table aria-labelledby="{view}-heading">'
            f'<thead><tr><th scope="col" class="number">{t("Rank")}</th><th scope="col">{t("Model")}</th><th scope="col">{t("Organization")}</th>'
            f'<th scope="col" class="center">{t("Open weights")}</th><th scope="col" class="number">{escape(t(task["name"]))}</th>'
            f'<th scope="col" class="number">{t("Sources")}</th></tr></thead>\n<tbody>\n{rows}\n</tbody></table></div>\n</div>\n</section>')
    return "\n".join(sections)


def leaderboard_sources(board: dict) -> str:
    names = {task["id"]: t(task["name"]) for task in board["tasks"]}
    return "\n".join(
        f'<tr><th scope="row">{link(s["url"], s["name"])}</th><td class="wrap">{escape(t_name(s["maintainer"]))}</td><td>{", ".join(names[task] for task in s["tasks"])}</td>'
        f'<td>{s["retrieved"] or missing(t("Unknown"))}</td></tr>' for s in board["sources"])


# Models page


def format_size(value: int) -> str:
    """85K, 9.6M, 316M, 2.5B, as formatSize() in assets/js/models.js."""
    unit, letter = (10**9, "B") if value >= 10**9 else (10**6, "M") if value >= 10**6 else (10**3, "K")
    tenths = math.floor(value * 10 / unit + 0.5)
    whole = tenths >= 1000 or tenths % 10 == 0
    return (str(math.floor(tenths / 10 + 0.5)) if whole else format_score(tenths / 10)) + letter


def models_table(features: dict) -> str:
    """Every release, newest first. Those without a date go last."""
    none = missing(t("Not stated"))
    text = lambda value: escape(t(value)) if value else none

    def two_lines(value: str | None, detail: str | None) -> str:
        first = text(value) if value or not detail else ""
        return f'<td>{first}' + (f'<span class="cell-detail">{escape(t(detail))}</span>' if detail else "") + "</td>"

    arrow = '<span aria-hidden="true">&nbsp;&nbsp;</span>'
    head = "".join(
        f'<th scope="col"{extra}>{t(name)}{mark}</th>' for name, extra, mark in [
            ("Model", ' class="sticky"', arrow), ("Organization", "", arrow),
            ("Released", ' aria-sort="descending"', '<span aria-hidden="true">&nbsp;▼</span>'),
            ("Primary task", "", arrow), ("Parameters", "", arrow), ("Open weights", ' class="center"', arrow),
            ("Architecture", "", arrow),
            ("Training data", "", arrow), ("What is different, according to its authors", "", "")])
    ordered = sorted(sorted(features["releases"], key=lambda m: name_key(m["name"])),
                     key=lambda m: m["date"] or "", reverse=True)
    rows = []
    for i, m in enumerate(ordered):
        open_weights = (f'<span><span aria-hidden="true">√</span> <span class="muted">{t("some sizes")}</span></span>'
                        if m["open_weights"] == "some" else weights(m["open_weights"]))
        rows.append(
            f'<tr{" class=" + chr(34) + "static-extra" + chr(34) if i >= MODEL_ROWS else ""}>'
            f'<th scope="row" class="sticky">{link(m["url"], m["name"])}</th>'
            f'<td>{escape(t_name(m["organization"])) if m["organization"] else none}</td>'
            f'<td>{time_tag(m["date"]) if m["date"] else none}</td><td>{text(m["primary_task"])}</td>'
            f'<td>{", ".join(map(format_size, m["parameters"])) or none}</td><td class="center">{open_weights}</td>'
            f'{two_lines(m["architecture"], m["architecture_detail"])}{two_lines(m["training_mix"], m["training_data"])}'
            f'<td>{text(m["highlight"])}</td></tr>')
    return f"<thead><tr>{head}</tr></thead>\n<tbody>\n" + "\n".join(rows) + "\n</tbody>"


# News page


def news_cards(news: dict) -> str:
    items = [i for i in news["items"] if i["type"] in NEWS_LABELS]
    items = sorted(sorted(items, key=lambda i: name_key(i["title"])), key=lambda i: i["date"], reverse=True)
    # The empty icon keeps the place of the one that news.js draws.
    return "\n".join(
        '<li class="news-card"><p class="news-meta">'
        '<svg class="news-icon" viewBox="0 0 11 11" aria-hidden="true" focusable="false"></svg>'
        f'<span class="news-type">{t(NEWS_LABELS[i["type"]])}</span>{time_tag(i["date"])}</p>'
        f'<h3 class="news-title">{link(i["url"], t(i["title"]), f""" title="{escape(t(i["title"]))}" """.rstrip())}</h3>'
        f'<p class="news-description">{escape(t(i["description"]))}</p></li>' for i in items)


# Head tags, robots.txt and the sitemap


def page_file(page: str, code: str) -> str:
    """The page's file, from the repository root."""
    return f"{'' if code == 'en' else code + '/'}{page}.html"


def page_url(page: str, code: str) -> str:
    return f"{SITE_URL.rstrip('/')}/{page_file(page, code).removesuffix('index.html')}"


def language_links(page: str) -> str:
    """The same page in each language. Relative links, so they also work from disk."""
    up = "" if language == "en" else "../"
    return "\n".join(
        f'<a href="{page + ".html" if code == language else up + page_file(page, code)}" lang="{tag}" hreflang="{tag}" '
        f'title="{name}"{" aria-current=" + chr(34) + "true" + chr(34) if code == language else ""}>{code.upper()}</a>'
        for code, (tag, name) in LANGUAGES.items())


def last_change(html: str) -> str:
    """The version tag of the page's files (?v=YYYY-MM-DD) is the date of its last change."""
    return max(re.findall(r"\?v=(\d{4}-\d{2}-\d{2})", html))


def head_tags(page: str, html: str) -> str:
    title = unescape(re.search(r"<title>(.*?)</title>", html, re.S)[1])
    description = unescape(re.search(r'<meta name="description" content="(.*?)">', html, re.S)[1])
    tag = LANGUAGES[language][0]
    tags = []
    if SITE_URL:
        tags.append(f'<link rel="canonical" href="{escape(page_url(page, language))}">')
        tags += [f'<link rel="alternate" hreflang="{other}" href="{escape(page_url(page, code))}">'
                 for code, (other, _) in LANGUAGES.items()]
        tags.append(f'<link rel="alternate" hreflang="x-default" href="{escape(page_url(page, "en"))}">')
    properties = {"og:type": "website", "og:site_name": SITE_NAME, "og:title": title, "og:description": description}
    if SITE_URL:
        properties["og:url"] = page_url(page, language)
        properties["og:image"] = f"{SITE_URL.rstrip('/')}/{SHARE_IMAGE}"
        properties["og:image:width"], properties["og:image:height"] = map(str, SHARE_IMAGE_SIZE)
        properties["og:image:alt"] = SHARE_IMAGE_TEXT
    tags += [f'<meta property="{k}" content="{escape(v)}">' for k, v in properties.items()]
    tags.append(f'<meta name="twitter:card" content="{"summary_large_image" if SITE_URL else "summary"}">')

    site = {"@type": "WebSite", "name": SITE_NAME, "alternateName": "Time Series Foundation Models Monitor",
            "inLanguage": tag, "author": MAINTAINER}
    if SITE_URL:
        site["url"] = page_url("index", language)
    if page == "index":
        data = {"@context": "https://schema.org", **site, "description": description}
    else:
        kind = {"about": "AboutPage", "news": "CollectionPage", "timeline": "CollectionPage", "models": "CollectionPage"}.get(page, "WebPage")
        data = {"@context": "https://schema.org", "@type": kind, "name": title, "description": description,
                "inLanguage": tag, "dateModified": last_change(html), "isPartOf": site}
        if SITE_URL:
            data["url"] = page_url(page, language)
    text = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    tags.append(f'<script type="application/ld+json">{text}</script>')
    return "\n".join(tags)


def fill(html: str, name: str, content: str) -> str:
    pattern = re.compile(rf"(<!-- prerender:{name} -->).*?(<!-- /prerender:{name} -->)", re.S)
    if len(pattern.findall(html)) != 1:
        raise SystemExit(f"Expected one pair of prerender:{name} markers.")
    edge = "\n" if content.startswith("<") else ""  # A plain value stays inside its sentence.
    return pattern.sub(lambda m: f"{m[1]}{edge}{content}{edge}{m[2]}", html)


def write_pages(code: str, board: dict, timeline: dict, features: dict, news: dict, updated: str) -> dict[str, str]:
    """Fill the pages of one language. Returns the date of the last change of each page."""
    global language, translations
    language = code
    translations = {} if code == "en" else load(f"i18n/{code}.js")
    untranslated.clear()
    blocks = {
        "index": {"timeline": home_timeline(timeline), "releases": home_releases(timeline),
                  "leaderboard": home_leaderboard(board)},
        "timeline": {"cards": timeline_cards(timeline), "count": str(len(timeline["models"]))},
        "leaderboard": {"table": leaderboard_table(board), "tasks": leaderboard_tasks(board),
                        "sources": leaderboard_sources(board)},
        "models": {"table": models_table(features)},
        "news": {"news": news_cards(news)},
        "about": {},
    }
    changes = {}
    for page in PAGES:
        path = ROOT / page_file(page, code)
        html = path.read_text()
        for name, content in {"head": head_tags(page, html), "languages": language_links(page),
                              "updated": f"{t('Last updated')} {time_tag(updated)}.", **blocks[page]}.items():
            html = fill(html, name, content)
        path.write_text(html)
        changes[page] = last_change(html)
    for text in script_texts():
        t(text)
    if untranslated:
        print(f"{code}: {len(untranslated)} texts without a translation in data/i18n/{code}.js:")
        for text in untranslated:
            print(f"  {text}")
    return changes


def main() -> None:
    codes = sys.argv[1:] or list(LANGUAGES)
    if unknown := set(codes) - set(LANGUAGES):
        raise SystemExit(f"Unknown language: {', '.join(sorted(unknown))}. Use {', '.join(LANGUAGES)}.")
    board, timeline, news = load("leaderboard.js"), load("timeline.js"), load("news.js")
    features = load("features.js")
    # One date for the whole site, shown in every footer: the latest change of any page.
    updated = max(last_change((ROOT / page_file(page, code)).read_text()) for code in LANGUAGES for page in PAGES)
    changes = {code: write_pages(code, board, timeline, features, news, updated) for code in codes}
    print(f"{len(timeline['models'])} timeline models, {len(board['models'])} leaderboard models, "
          f"{len(news['items'])} news items -> {len(PAGES)} pages in {', '.join(codes)}")
    if sys.argv[1:]:
        return

    robots = "# Every crawler is welcome, including those of AI search and AI training.\nUser-agent: *\nAllow: /\n"
    sitemap = ROOT / "sitemap.xml"
    if SITE_URL:
        robots += f"\nSitemap: {page_url('index', 'en')}sitemap.xml\n"
        urls = "".join(f"  <url><loc>{escape(page_url(p, code))}</loc><lastmod>{d}</lastmod></url>\n"
                       for code, dates in changes.items() for p, d in dates.items())
        sitemap.write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                           f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n')
    else:
        print("SITE_URL is empty: no canonical addresses and no sitemap.xml.")
    (ROOT / "robots.txt").write_text(robots)


if __name__ == "__main__":
    main()
