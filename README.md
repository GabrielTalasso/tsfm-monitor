# TSFM Monitor

A website that follows time series foundation models (TSFMs): models pretrained on many time series, which can be applied to new data often without training a new model for each case. It shows which models exist, what each is for, and how they compare.

Website: <https://gabrieltalasso.github.io/tsfm-monitor/>

## Pages

- **Timeline**: model releases by date, with the purpose, organization and links of each model.
- **Leaderboard**: results from public leaderboards, combined into one score per task (forecasting, anomaly detection and classification) and an overall score for models with results in all three.
- **News**: new models, papers, benchmarks, datasets and leaderboards.
- **About**: what the site is and how scores work.

## Run locally

The site is plain HTML, CSS and JavaScript, with no build step. From the repository root:

```sh
python3 -m http.server 8000
```

Then open <http://localhost:8000>.

## Update the data

The Python scripts in `pipeline/` download the source leaderboards, compute the scores and write the data into the pages. See [pipeline/README.md](pipeline/README.md) for the steps.

## How scores work

On each source leaderboard, foundation models get 0 to 100 points by position: 100 for the first, 0 for the last. A task score is the average over the sources that tested the model, and the overall score is the average of the three task scores. Details are in [docs/method/forecasting.md](docs/method/forecasting.md) and [docs/method/tasks.md](docs/method/tasks.md).

## Repository layout

| Path | Contents |
|---|---|
| `*.html`, `assets/` | Site pages, styles, scripts and fonts |
| `data/` | Model registry, source results, scores and the files the pages read |
| `pipeline/` | Scripts that update the data |
| `docs/method/` | Scoring method |

## Credits

All results belong to the original leaderboards: BOOM, CAFE, CREF, fev-bench, GIFT-Eval, Impermanent, TIME, TS-Arena, TSB-AD and TSC-FM. Links and terms are in [data/README.md](data/README.md). Please cite them when you use these results.

The fonts, Departure Mono and JetBrains Mono, are under the SIL Open Font License 1.1.

Maintained by [Gabriel Talasso](https://gabrieltalasso.github.io/).
