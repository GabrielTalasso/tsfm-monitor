# Pipeline

Fetches the source leaderboards, reproduces each one's main ordering, and computes the scores. The method is described in `docs/method/forecasting.md` and `docs/method/tasks.md`.

## Run

From the repository root, with Python 3.10 or later and the packages in `requirements.txt`:

```sh
python3 -m pipeline.check_lists  # curated lists of models -> what the site does not have yet (writes only snapshots)
python3 -m pipeline.extract      # download sources -> data/records/<task>.csv
python3 -m pipeline.score        # registry + records -> data/scores/<task>.csv
python3 -m pipeline.evidence     # model links per source entry, to review new names
python3 -m pipeline.export       # scores + registry -> data/leaderboard.js (read by the site)
python3 -m pipeline.timeline     # data/releases.csv -> data/timeline.js (read by the site)
python3 -m pipeline.features     # data/releases.csv, features.csv, models.csv -> data/features.js (read by the site)
python3 -m pipeline.pages        # official pages of each new model -> cache/<date>/, text only (not in git)
python3 -m pipeline.prerender    # data/*.js -> the HTML pages, robots.txt, sitemap.xml
```

- Downloads are cached in `cache/<date>/` and are not part of the repository. `--refresh` downloads again. `--only gift-eval,time` runs some sources and keeps the rows of the others; `--task classification` runs one task.
- TIME downloads about 5,500 small files. When Hugging Face rate-limits the requests, the run waits and resumes from the cache.
- `check_lists` reads every row of kind `list` in `data/model-sources.csv` and compares it with the site's models, papers, repositories and News, and with the list's previous snapshot in `data/snapshots/<date>/lists/` (ignored by git). It prints the entries that are new and not on the site; `--all` adds the older ones, `--only <ids>` runs some lists. Broad paper lists are filtered to entries that look related to foundation or pretrained models, and the output says so. A list that cannot be read is reported as FAILED and the command ends with an error. It needs only the Python standard library. A list only points to a model: the values on the site are read on the developer's page.

- `pages` saves the official pages of each release that has none yet, with an `index.json` that gives the link, the file and the date of each one. `--add "<release>" <url>` saves an extra page and `--check` lists what is missing. Of a PDF it keeps only the text, and it needs `pdftotext` (poppler-utils) for that. The pages belong to their authors: they stay on the machine that runs it.
- `prerender` writes the lists and tables into the HTML pages, because most AI crawlers do not run JavaScript. Run it last, after every change to `data/leaderboard.js`, `data/timeline.js`, `data/features.js`, `data/news.js` or `data/i18n/*.js`, and after changing the version tags. It replaces only the text between the `prerender` markers. Its markup repeats what the page scripts draw: when one changes, change the other.
- Languages: the English pages are in the repository root, Portuguese in `pt/` and Spanish in `es/`. The text of each page is written by hand in each folder. Texts from the data and the page scripts are translated in `data/i18n/<language>.js`, keyed by the English text. `prerender` lists the texts that have no translation; they show in English until one is added. `python3 -m pipeline.prerender pt` writes one language only.
- `prerender` also writes the pages of the main model families, `models/<id>.html`, whole and in every language. The families are in `FAMILIES` in `pipeline/prerender.py`; their models are those with the same `family` and `organization` in `data/models.csv`, so fill in `family` when adding a model to one of them.
- `prerender` also writes the pages of the main domains, `domains/<id>.html`, whole and in every language. Their texts, sources and icons are in `pipeline/domains.py`; their models are the releases with that `domain` in `data/features.csv`.
- `SITE_URL` in `pipeline/prerender.py` is the public address. If it is empty, the pages have no canonical address and `sitemap.xml` is not written.

## Files

| File | What it holds |
|---|---|
| `data/records/<task>.csv` | One file per task (`forecasting`, `anomaly_detection`, `classification`). Every entry of every source, in the source's main order, with the source's own label and ordering value. |
| `data/records/<task>-sources.json` | Source metadata and retrieval date. |
| `data/models.csv` | Foundation models: one row per model and size. `url` is the official page the site links to: the weights page the developer publishes (usually Hugging Face), or the developer's own page when there are no public weights. `open_weights` is `yes` when that page holds downloadable weight files (sometimes after accepting terms), `no` when the developer publishes none (an API-only model, or a model card without files), and empty when not checked; `open_weights_checked` is the date of the check. `parameters` is the size of the model, a whole number, and `parameters_source` says where it was read; both are empty when no page states it. |
| `data/model-sources.csv` | Where the models come from: `list` rows are the curated lists that `check_lists` reads, `primary` rows are the kinds of page where the values are read. `prerender` writes it as the Sources table at the end of the Models page. `retrieved` is the date each one was last checked. |
| `data/features.csv` | The characteristics on the Models page, curated by hand: one row per release, with its primary task, domain, architecture, type, output, maximum context, series, covariates, what its authors present as different, and the pages that were opened. Column details and the allowed values are in `pipeline/features.py`. |
| `data/releases.csv` | The releases on the timeline and on the Models page, curated by hand: one row per release, with its date (empty when not verified; the release is then on the Models page only) and where the date comes from, a one-sentence purpose, the arXiv paper and the models it covers. Column details are in `pipeline/timeline.py`. |
| `data/aliases.csv` | Links each source name to a `model_id`, with the evidence. An empty `model_id` means the entry was reviewed and left out; `note` says why. |
| `data/scores/<task>.csv` | Task score (`score` as shown, `score_exact` before rounding, used for the overall score), rank and per-source 0-100 values. |

## Weekly update

1. Run `check_lists` to find new models, then `extract`, then `score`.
2. `score` lists every source entry that is not in `data/aliases.csv` yet, and exits with an error.
3. Add each new name to `data/aliases.csv`, with a new row in `data/models.csv` if needed. Use `evidence` to see the link the source publishes.
4. Every foundation model goes in `data/models.csv`, `data/releases.csv` and `data/features.csv`, whether a source lists it or not (only in `data/models.csv` when it has no public page and no information): check its official page for weight files, size, primary task, domain and architecture. The site marks a model without a rank as not on the leaderboard. `features` lists the models that are in no release yet and the releases without characteristics.
5. Two names are the same model only with evidence: the same weights repository, or the same name with explicit version and size. Otherwise leave `model_id` empty and write the reason in `note`.
