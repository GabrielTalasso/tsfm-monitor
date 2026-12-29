# Pipeline

Fetches the source leaderboards, reproduces each one's main ordering, and computes the scores. The method is described in `docs/method/forecasting.md` and `docs/method/tasks.md`.

## Run

From the repository root, with Python 3.10 or later and the packages in `requirements.txt`:

```sh
python3 -m pipeline.extract      # download sources -> data/records/<task>.csv
python3 -m pipeline.score        # registry + records -> data/scores/<task>.csv
python3 -m pipeline.evidence     # model links per source entry, to review new names
python3 -m pipeline.export       # scores + registry -> data/leaderboard.js (read by the site)
python3 -m pipeline.timeline     # data/releases.csv -> data/timeline.js (read by the site)
python3 -m pipeline.prerender    # data/*.js -> the HTML pages, robots.txt, sitemap.xml
```

- Downloads are cached in `cache/<date>/` and are not part of the repository. `--refresh` downloads again. `--only gift-eval,time` runs some sources and keeps the rows of the others; `--task classification` runs one task.
- TIME downloads about 5,500 small files. When Hugging Face rate-limits the requests, the run waits and resumes from the cache.

- `prerender` writes the lists and tables into the HTML pages, because most AI crawlers do not run JavaScript. Run it last, after every change to `data/leaderboard.js`, `data/timeline.js`, `data/news.js` or `data/i18n/*.js`, and after changing the version tags. It replaces only the text between the `prerender` markers. Its markup repeats what the page scripts draw: when one changes, change the other.
- Languages: the English pages are in the repository root, Portuguese in `pt/` and Spanish in `es/`. The text of each page is written by hand in each folder. Texts from the data and the page scripts are translated in `data/i18n/<language>.js`, keyed by the English text. `prerender` lists the texts that have no translation; they show in English until one is added. `python3 -m pipeline.prerender pt` writes one language only.
- `SITE_URL` in `pipeline/prerender.py` is the public address. If it is empty, the pages have no canonical address and `sitemap.xml` is not written.

## Files

| File | What it holds |
|---|---|
| `data/records/<task>.csv` | One file per task (`forecasting`, `anomaly_detection`, `classification`). Every entry of every source, in the source's main order, with the source's own label and ordering value. |
| `data/records/<task>-sources.json` | Source metadata and retrieval date. |
| `data/models.csv` | Foundation models: one row per model and size. `url` is the official page the site links to: the weights page the developer publishes (usually Hugging Face), or the developer's own page when there are no public weights. `open_weights` is `yes` when that page holds downloadable weight files (sometimes after accepting terms), `no` when the developer publishes none (an API-only model, or a model card without files), and empty when not checked; `open_weights_checked` is the date of the check. |
| `data/releases.csv` | The timeline, curated by hand: one row per release, with its date and where the date comes from, a one-sentence purpose, the arXiv paper and the models it covers. Column details are in `pipeline/timeline.py`. |
| `data/aliases.csv` | Links each source name to a `model_id`, with the evidence. An empty `model_id` means the entry was reviewed and left out; `note` says why. |
| `data/scores/<task>.csv` | Task score, rank and per-source 0-100 values. |

## Weekly update

1. Run `extract`, then `score`.
2. `score` lists every source entry that is not in `data/aliases.csv` yet, and exits with an error.
3. Add each new name to `data/aliases.csv`, with a new row in `data/models.csv` if needed. Use `evidence` to see the link the source publishes.
4. For a new ranked model, check its official page for weight files and fill `open_weights`; add it to `data/releases.csv` when its date can be verified. A model that no source lists, new or older, also goes in `data/releases.csv`; the timeline marks it as not on the leaderboard. `timeline` lists ranked models that are not on the timeline yet.
5. Two names are the same model only with evidence: the same weights repository, or the same name with explicit version and size. Otherwise leave `model_id` empty and write the reason in `note`.
