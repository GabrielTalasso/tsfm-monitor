"""Write the site's data into the HTML pages, so that it can be read without JavaScript.

Run from the repository root:  python3 -m pipeline.prerender
Run it after every change to data/leaderboard.js, data/timeline.js, data/features.js,
data/news.js, data/model-sources.csv or data/i18n/*.js. With a language code (python3 -m pipeline.prerender pt), it writes only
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

The pages of the main model families, models/<id>.html, and of the main domains,
domains/<id>.html, are written whole by this script.
"""
from __future__ import annotations

import csv
import json
import math
import re
import sys
from html import escape, unescape

from .common import DATA, ROOT
from .domains import DOMAIN_PAGES

# Folder of each language's pages -> language tag and name. English is in the root.
LANGUAGES = {"en": ("en", "English"), "pt": ("pt-BR", "Português"), "es": ("es", "Español")}

# The public address of the site (own domain on GitHub Pages, set on 2026-12-30).
# If it is empty, the pages get no canonical address and there is no sitemap.
SITE_URL = "https://tsfm-monitor.com"

SITE_NAME = "TSFM Monitor"
# Shown next to a shared link on social networks; the same picture, in English, for every page.
SHARE_IMAGE = "assets/icons/share.png"
SHARE_IMAGE_SIZE = (1200, 630)
SHARE_IMAGE_TEXT = "Time Series Foundation Models Monitor, with releases, performance, weights and news"
MAINTAINER = {
    "@type": "Person",
    "name": "Gabriel Talasso",
    "url": "https://gabrieltalasso.github.io/",
    "sameAs": ["https://www.linkedin.com/in/gabriel-ukstin-talasso/"],
}
PAGES = ["index", "timeline", "leaderboard", "models", "news", "about"]

# The best-known model families, each with its own page, models/<id>.html, written whole by
# this script (maintainer request, 2026-12-30). The order is that of the "Main models" box on
# the home page, which shows the first five and then the other five. "family" and
# "organization" are as in data/models.csv; models of the same family by another developer are
# left out. "own" lists the leaderboards run by the developer's own organization.
FAMILIES = [
    {"id": "chronos", "family": "Chronos", "organization": "Amazon", "own": ["fev-bench", "cref"]},
    {"id": "timesfm", "family": "TimesFM", "organization": "Google Research", "own": []},
    {"id": "toto", "family": "Toto", "organization": "Datadog", "own": ["boom"]},
    {"id": "moirai", "family": "Moirai", "organization": "Salesforce AI Research", "own": ["gift-eval"]},
    {"id": "timestral", "family": "Timestral", "organization": "Mistral AI", "own": []},
    {"id": "tirex", "family": "TiRex", "organization": "NX-AI", "own": []},
    {"id": "t0", "family": "t0", "organization": "The Forecasting Company", "own": []},
    {"id": "flowstate", "family": "FlowState", "organization": "IBM Research", "own": []},
    {"id": "sundial", "family": "Sundial", "organization": "Tsinghua University", "own": []},
    {"id": "ttm", "family": "TTM", "organization": "IBM Research", "own": []},
]

# Keep in step with the JavaScript files.
HOME_PER_TASK = 5
HOME_RELEASES = 6
LEADERBOARD_ROWS = 15
MODEL_ROWS = 15
TIMELINE_CARDS = 10
NEWS_LABELS = {"model": "Model", "paper": "Paper", "benchmark": "Benchmark", "dataset": "Dataset",
               "leaderboard": "Leaderboard"}

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]

# After the subtitle of the timeline page, "Models are reaching escape velocity" (maintainer
# request, 2026-12-31): a planet with a ring, on the same 11 x 11 grid as the other icons.
PLANET = [
    "........###",
    "...####...#",
    "..######.#.",
    ".######.##.",
    ".#####.###.",
    ".####.####.",
    ".###.#####.",
    ".##.######.",
    ".#.######..",
    "#...####...",
    "###........",
]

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
    """Every literal text that the page scripts pass to t(), and the header buttons."""
    texts = ["Dark mode", "Menu", "Organization not stated"]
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
        items.append(f'<li>{link(m["url"], m["name"])} ({time_tag(m["date"])}{organization}). '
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


def home_month(timeline: dict) -> str:
    """The month of the releases shown; the first and the last one when they span several."""
    dates = [m["date"] for m in newest_first(timeline["models"])[:HOME_RELEASES]]
    months = [t(MONTHS[int(d[5:7]) - 1]) for d in (dates[-1], dates[0])]
    return months[0] if dates[-1][:7] == dates[0][:7] else "–".join(months)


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


def main_models(families: list[dict], leave_out: str = "") -> str:
    """The boxes that open the family pages, on the home page and at the end of each family page."""
    items = []
    for f in families:
        if f["id"] == leave_out:
            continue
        latest = f["releases"][0]
        items.append(
            f'<li><p class="release-name"><a href="models/{f["id"]}.html">{escape(f["family"])}</a></p>'
            f'<p class="release-meta">{escape(t_name(f["organization"]))}</p>'
            f'<p>{t("The latest release is {name}, from {date}.", name=escape(latest["name"]), date=time_tag(latest["date"]))}</p></li>')
    return "\n".join(items)


def pixel_icon(pixels: list[str], css_class: str = "domain-icon") -> str:
    """An 11 x 11 icon in the text color, as pixelIcon() in assets/js/news.js."""
    rects = "".join(f'<rect x="{run.start()}" y="{y}" width="{len(run[0])}" height="1"/>'
                    for y, row in enumerate(pixels) for run in re.finditer("#+", row))
    return f'<svg class="{css_class}" viewBox="0 0 11 11" aria-hidden="true" focusable="false">{rects}</svg>'


def main_domains(domains: list[dict], leave_out: str = "") -> str:
    """The boxes that open the domain pages, on the home page and at the end of each domain page."""
    return "\n".join(
        f'<li>{pixel_icon(d["pixels"])}<p class="release-name"><a href="domains/{d["id"]}.html">{escape(t(d["name"]))}</a></p>'
        f'<p>{escape(t(d["short"]))}</p><p class="release-meta">{escape(t("{count} models", count=len(d["releases"])))}</p></li>'
        for d in domains if d["id"] != leave_out)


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


def leaderboard_summary(board: dict) -> str:
    """One sentence with the first place of each view. Models that share it are all named."""
    first = {}
    for view in ["overall", *(task["id"] for task in board["tasks"])]:
        models = sorted((m for m in board["models"] if rank_of(m, board["models"], view) == 1),
                        key=lambda m: name_key(m["name"]))
        first[view] = f" {t('and')} ".join(link(m["url"], m["name"]) for m in models)
    date = max(s["retrieved"] for s in board["sources"])
    return "<p>" + t("On {date}, first place was held by {forecasting} in forecasting, {anomaly_detection} in anomaly detection, "
                     "{classification} in classification, and {overall} overall.", date=time_tag(date), **first) + "</p>"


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


def model_sources() -> str:
    """Where the models come from: the lists used to find them, then the pages where the values are read."""
    with (DATA / "model-sources.csv").open(newline="") as file:
        sources = list(csv.DictReader(file))
    groups = {"list": t("Lists used to find models"), "primary": t("Pages where the values are read")}
    if unknown := {s["kind"] for s in sources} - set(groups):
        raise SystemExit(f"Unknown kind in data/model-sources.csv: {', '.join(sorted(unknown))}.")
    bodies = []
    for kind, title in groups.items():
        rows = "\n".join(
            f'<tr><th scope="row" class="wrap">{link(s["url"], t_name(s["name"]))}</th>'
            f'<td>{escape(t_name(s["maintainer"]))}</td><td class="wrap">{escape(t(s["covers"]))}</td>'
            f'<td>{time_tag(s["retrieved"]) if s["retrieved"] else missing(t("Unknown"))}</td></tr>'
            for s in sources if s["kind"] == kind)
        bodies.append(f'<tbody>\n<tr><th scope="rowgroup" colspan="4" class="muted">{escape(title)}</th></tr>\n{rows}\n</tbody>')
    return "\n".join(bodies)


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


def format_steps(value: int) -> str:
    """32,768, as formatSteps() in assets/js/models.js."""
    return f"{value:,}".replace(",", "," if language == "en" else ".")


def models_table(features: dict) -> str:
    """Every release, newest first. Those without a date go last. All the details are in the
    HTML; on the Models page, models.js shows the longer ones on request instead."""
    none = missing(t("Not stated"))
    text = lambda value: escape(t(value)) if value else none

    def two_lines(value: str | None, detail: str | None) -> str:
        return with_detail(escape(t(value)) if value else "", escape(t(detail)) if detail else "")

    def with_detail(value: str, detail: str) -> str:
        first = value or ("" if detail else none)
        return f'<td>{first}' + (f'<span class="cell-detail">{detail}</span>' if detail else "") + "</td>"

    join = lambda values: escape(", ".join(map(t, values)))

    def context(m: dict) -> str:
        value = format_steps(m["max_context"]) if m["max_context"] else escape(t("No fixed limit")) if m["no_context_limit"] else ""
        return with_detail(value, escape(" ".join(map(t, m["context_detail"]))))

    arrow = '<span aria-hidden="true">&nbsp;&nbsp;</span>'
    head = "".join(
        f'<th scope="col"{extra}>{t(name)}{mark}</th>' for name, extra, mark in [
            ("Model", ' class="sticky"', arrow), ("Organization", "", arrow),
            ("Released", ' aria-sort="descending"', '<span aria-hidden="true">&nbsp;▼</span>'),
            ("Primary task", "", arrow), ("Type", "", arrow), ("Domain", "", arrow), ("Parameters", "", arrow),
            ("Open weights", ' class="center"', arrow), ("Architecture", "", arrow),
            ("Output", "", arrow), ("Max. context", "", arrow), ("Series", "", arrow), ("Covariates", "", arrow),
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
            f'<td>{join(m["types"]) or none}</td><td>{text(m["domain"])}</td>'
            f'<td>{", ".join(map(format_size, m["parameters"])) or none}</td><td class="center">{open_weights}</td>'
            f'{two_lines(m["architecture"], m["architecture_detail"])}'
            f'{with_detail(join(m["outputs"]), escape(t(m["output_detail"])) if m["output_detail"] else "")}{context(m)}'
            f'{two_lines(m["series"], m["series_detail"])}{two_lines(m["covariates"], m["covariates_detail"])}'
            f'{two_lines(m["training_mix"], m["training_data"])}'
            f'<td>{f"""<span class="cell-text">{text(m["highlight"])}</span>""" if m["highlight"] else none}</td></tr>')
    return f"<thead><tr>{head}</tr></thead>\n<tbody>\n" + "\n".join(rows) + "\n</tbody>"


# Family pages: models/<id>.html


def load_families(board: dict, timeline: dict, features: dict) -> list[dict]:
    """FAMILIES, each with its releases (newest first), their characteristics and its scores."""
    rows = lambda name: list(csv.DictReader((DATA / name).open()))
    registry = {m["model_id"]: m for m in rows("models.csv")}
    of_release = {r["name"]: r["model_ids"].split() for r in rows("releases.csv")}
    by_source = {r["model_id"]: json.loads(r["per_source"]) for r in rows("scores/forecasting.csv")}
    families = []
    for f in FAMILIES:
        ids = [i for i, m in registry.items() if (m["family"], m["organization"]) == (f["family"], f["organization"])]
        names = {registry[i]["name"] for i in ids}
        mine = lambda items: [m for m in items if set(of_release.get(m["name"], [])) & set(ids)]
        family = {**f, "releases": newest_first(mine(timeline["models"])),
                  "features": {"releases": mine(features["releases"])},
                  "scored": [m for m in board["models"] if m["name"] in names],
                  "by_source": {registry[i]["name"]: (registry[i]["url"], by_source[i]) for i in ids if i in by_source}}
        if not family["releases"] or not family["by_source"]:
            raise SystemExit(f"No releases or no results for the family {f['family']}.")
        families.append(family)
    return families


def family_releases(family: dict) -> str:
    items = []
    for m in family["releases"]:
        label = escape(t("Paper for {name}", name=m["name"]))
        paper = (f'<p>{link(m["links"]["paper"], t("Paper"), f""" aria-label="{label}" """.rstrip())}</p>'
                 if m["links"].get("paper") else "")
        items.append(f'<li><h3 class="release-name">{link(m["url"], m["name"])}</h3>'
                     f'<p class="release-meta">{time_tag(m["date"])}</p><p>{escape(t(m["purpose"]))}</p>{paper}</li>')
    return "\n".join(items)


def family_scores(family: dict, board: dict) -> str:
    """The scores of the leaderboard page, with the rank among all its models."""
    views = [("forecasting", "Forecasting"), ("anomaly_detection", "Anomaly detection"),
             ("classification", "Classification"), ("overall", "Overall")]

    def cell(m: dict, view: str) -> str:
        if m["scores"][view] is None:
            return f'<td class="number">{missing(t("No result"))}</td>'
        return (f'<td class="number">{format_score(m["scores"][view])} '
                f'<span class="muted">(#{rank_of(m, board["models"], view)})</span></td>')

    ordered = sorted(family["scored"], key=lambda m: (-(m["scores"]["forecasting"] or -1), name_key(m["name"])))
    rows = "\n".join(f'<tr><th scope="row" class="sticky">{link(m["url"], m["name"])}</th>'
                     + "".join(cell(m, view) for view, _ in views) + "</tr>" for m in ordered)
    head = "".join(f'<th scope="col" class="number">{t(name)}</th>' for _, name in views)
    return (f'<thead><tr><th scope="col" class="sticky">{t("Model")}</th>{head}</tr></thead>\n<tbody>\n{rows}\n</tbody>')


def family_sources(family: dict, board: dict) -> str:
    """The 0-100 forecasting score on each leaderboard, also for models on only one."""
    used = {s for _, scores in family["by_source"].values() for s in scores}
    sources = [s for s in board["sources"] if s["id"] in used]
    head = "".join(f'<th scope="col" class="number">{link(s["url"], s["name"])}{" *" if s["id"] in family["own"] else ""}</th>'
                   for s in sources)
    average = lambda scores: sum(scores.values()) / len(scores)
    ordered = sorted(family["by_source"].items(), key=lambda x: (-len(x[1][1]), -average(x[1][1]), name_key(x[0])))
    rows = "\n".join(
        f'<tr><th scope="row" class="sticky">{link(url, name)}</th>' + "".join(
            f'<td class="number">{format_score(scores[s["id"]]) if s["id"] in scores else missing(t("No result"))}</td>'
            for s in sources) + "</tr>" for name, (url, scores) in ordered)
    return f'<thead><tr><th scope="col" class="sticky">{t("Model")}</th>{head}</tr></thead>\n<tbody>\n{rows}\n</tbody>'


def family_page(family: dict, families: list[dict], board: dict, updated: str) -> str:
    """The whole page. The header and the footer come from the About page of the same language."""
    page = f"models/{family['id']}"
    values = {"name": family["family"], "organization": t_name(family["organization"])}
    text = lambda template, **more: escape(t(template, **values, **more))
    used = {s for _, scores in family["by_source"].values() for s in scores}
    own = f'<p class="section-note">{text("* Run by the organization that develops these models.")}</p>' if used & set(family["own"]) else ""
    date = max(s["retrieved"] for s in board["sources"])
    # Not every family has a model with enough sources to be on the leaderboard page.
    scores = (f'<h3 id="scores-heading">{text("Scores by task")}</h3>\n'
              f'<p>{text("Scores from 0 to 100, higher is better. In parentheses, the rank among all models on the leaderboard.")}</p>\n'
              f'<div class="table-scroll"><table aria-labelledby="scores-heading">{family_scores(family, board)}</table></div>\n'
              if family["scored"] else "")
    main = f"""<main id="main">
      <h1>{escape(family["family"])} <span class="title-tagline">– {text("Time series foundation models by {organization}")}</span></h1>
      <p class="lead">{text("Every {name} release followed by this site, with its sizes, architecture and results on public leaderboards.")}</p>

      <section class="panel" aria-labelledby="releases-heading">
      <h2 id="releases-heading">{text("Releases")}</h2>
      <ol class="release-list">
{family_releases(family)}
      </ol>
      </section>

      <section class="panel" aria-labelledby="results-heading">
      <h2 id="results-heading">{text("Results on public leaderboards")}</h2>
      <div class="panel-body">
{scores}<h3 id="by-source-heading">{text("Forecasting, by leaderboard")}</h3>
<p>{text("The position on each leaderboard, among foundation models, from 100 (first) to 0 (last).")}</p>
<div class="table-scroll"><table aria-labelledby="by-source-heading">{family_sources(family, board)}</table></div>
{own}
<p class="section-note">{text("Results retrieved up to {date}.", date=date)} <a href="about.html">{text("How scores work")}</a>. <a href="leaderboard.html">{text("Full leaderboard")}</a>.</p>
      </div>
      </section>

      <section class="panel is-wide" aria-labelledby="models-heading">
      <h2 id="models-heading">{text("Model characteristics")}</h2>
      <div class="panel-body">
      <div class="table-scroll"><table id="models" aria-labelledby="models-heading">{models_table(family["features"])}</table></div>
      </div>
      </section>

      <section class="panel is-quiet" aria-labelledby="others-heading">
      <h2 id="others-heading">{text("Other main models")}</h2>
      <ul class="release-list">
{main_models(families, leave_out=family["id"])}
      </ul>
      </section>
    </main>"""
    title = text("{name} Time Series Models, Sizes and Results") + f" | {SITE_NAME}"
    description = text("{name}, time series foundation models by {organization}, with releases, sizes, architecture, open weights and results on public leaderboards.")
    return whole_page(page, title, description, main, updated)


def whole_page(page: str, title: str, description: str, main: str, updated: str) -> str:
    """A page of a subfolder. The header and the footer come from the About page of the same language."""
    html = (ROOT / page_file("about", language)).read_text()
    for pattern, new in [(r"<!DOCTYPE html>", "<!DOCTYPE html>\n<!-- Written by pipeline/prerender.py. Do not edit by hand. -->"),
                         (r"<title>.*?</title>", f"<title>{title}</title>"),
                         (r'<meta name="description" content=".*?">', f'<meta name="description" content="{description}">'),
                         (r' aria-current="page"', ""), (r'<main id="main">.*?</main>', main)]:
        html, count = re.subn(pattern, lambda _: new, html, flags=re.S | re.I)
        if count != 1:
            raise SystemExit(f"Expected one match of {pattern} in {page_file('about', language)}.")
    html = fill(html, "languages", language_links(page))
    html = fill(html, "updated", f"{t('Last updated')} {time_tag(updated)}.")
    html = fill(html, "head", head_tags(page, html))
    # The page is one folder below the others, so its relative links go one level up.
    return re.sub(r'\b(href|src)="(?![a-z]+:|#)(?:\./)?', r'\1="../', html)


# Domain pages: domains/<id>.html


def load_domains(timeline: dict, features: dict) -> list[dict]:
    """DOMAIN_PAGES, each with the releases built for it, newest first."""
    domain_of = {f["name"]: f["domain"] for f in features["releases"]}
    domains = [{**d, "releases": newest_first([m for m in timeline["models"] if domain_of.get(m["name"]) in d["domains"]])}
               for d in DOMAIN_PAGES]
    if few := [d["name"] for d in domains if len(d["releases"]) < 2]:
        raise SystemExit(f"Domain pages with fewer than two models: {', '.join(few)}.")
    return domains


def domain_page(domain: dict, domains: list[dict], general: int, updated: str) -> str:
    """The whole page. The last box of the models links to the Models page, for the general models."""
    text = lambda template, **more: escape(t(template, name=t(domain["name"]), **more))
    paragraphs = "\n".join(f"<p>{text(p)}</p>" for p in domain["text"])
    links = [link(url, name) for name, url in domain["sources"]]
    sources = f'{", ".join(links[:-1])} {t("and")} {links[-1]}'
    field = t(domain["name"])
    main = f"""<main id="main">
      <h1>{pixel_icon(domain["pixels"])} {text(domain["name"])} <span class="title-tagline">– {text("Models by domain")}</span></h1>
{paragraphs}
<p class="section-note">{t("This text is based on {sources}.", sources=sources)}</p>

      <section class="panel" aria-labelledby="releases-heading">
      <h2 id="releases-heading">{text("Models built for this domain")}</h2>
      <ol class="release-list">
{family_releases(domain)}
<li class="is-general"><h3 class="release-name"><a href="models.html">{text("General models")} <span aria-hidden="true">→</span></a></h3><p class="release-meta">{text("{count} models", count=general)}</p><p>{text("Models made for series of any domain, which can also be used in this one.")}</p></li>
      </ol>
      </section>

      <section class="panel is-quiet" aria-labelledby="others-heading">
      <h2 id="others-heading">{text("Other main domains")}</h2>
      <ul class="release-list main-domains is-others">
{main_domains(domains, leave_out=domain["id"])}
      </ul>
      </section>
    </main>"""
    title = text("Time Series Foundation Models for {name}") + f" | {SITE_NAME}"
    description = text("How time series foundation models are used in {field}, why they matter there, and the models built for this field.",
                       field=field[0].lower() + field[1:])
    return whole_page(f"domains/{domain['id']}", title, description, main, updated)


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
    """The same page in each language. The home pages are linked by folder, without index.html."""
    up = "" if language == "en" else "../"

    def address(code: str) -> str:
        path = page + ".html" if code == language else up + page_file(page, code)
        return path.removesuffix("index.html") or "./"

    return "\n".join(
        f'<a href="{address(code)}" lang="{tag}" hreflang="{tag}" '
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


def write_pages(code: str, board: dict, timeline: dict, features: dict, news: dict, families: list[dict],
                domains: list[dict], updated: str) -> dict[str, str]:
    """Fill the pages of one language. Returns the date of the last change of each page."""
    global language, translations
    language = code
    translations = {} if code == "en" else load(f"i18n/{code}.js")
    untranslated.clear()
    blocks = {
        "index": {"timeline": home_timeline(timeline), "releases": home_releases(timeline),
                  "month": home_month(timeline),
                  "leaderboard": home_leaderboard(board), "main-models": main_models(families),
                  "main-domains": main_domains(domains)},
        "timeline": {"cards": timeline_cards(timeline), "count": str(len(timeline["models"])),
                     "icon": pixel_icon(PLANET, "tagline-icon")},
        "leaderboard": {"summary": leaderboard_summary(board), "table": leaderboard_table(board), "tasks": leaderboard_tasks(board),
                        "sources": leaderboard_sources(board)},
        "models": {"table": models_table(features), "model-sources": model_sources()},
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
    whole = {f"models/{f['id']}": family_page(f, families, board, updated) for f in families}
    general = sum(m["domain"] == "General" for m in features["releases"])
    whole |= {f"domains/{d['id']}": domain_page(d, domains, general, updated) for d in domains}
    for page, html in whole.items():
        path = ROOT / page_file(page, code)
        path.parent.mkdir(exist_ok=True)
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
    families = load_families(board, timeline, features)
    domains = load_domains(timeline, features)
    # One date for the whole site, shown in every footer: the latest change of any page.
    updated = max(last_change((ROOT / page_file(page, code)).read_text()) for code in LANGUAGES for page in PAGES)
    changes = {code: write_pages(code, board, timeline, features, news, families, domains, updated) for code in codes}
    print(f"{len(timeline['models'])} timeline models, {len(board['models'])} leaderboard models, "
          f"{len(news['items'])} news items -> {len(PAGES) + len(families) + len(domains)} pages in {', '.join(codes)}")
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
