# Forecasting score: method

Status: decided with the maintainer on 2026-12-20. This page records the method and how each source's own ordering is reproduced. The plain-language summary for the site will be written from it.

## Method

1. For each source, take the source's **main ordering**: the order its leaderboard shows by default.
2. Remove every entry that is not a foundation model, such as agents, fine-tuned systems, statistical methods and deep learning baselines. The list of foundation models is `data/models.csv`. Each source's names are linked to it in `data/aliases.csv`.
3. Give each remaining model a value from **0 to 100 by position**: 1st place gets 100 and last place gets 0, with equal steps between them. A source with a single foundation model gives it 100.
4. A model's **forecasting score** is the plain average of its 0-100 values over the sources where it appears.
5. A model is **ranked** only with at least **2 sources**. Models with 1 source are listed as provisional, without a rank.
6. Model sizes are separate entries.
7. Some sources flag models that may have seen test data. These flags do not change the scores, apart from the order a source itself uses (see GIFT-Eval below).

## Main ordering of each source

Each ordering was checked in the source's own code on 2026-12-20.

| Source | Main ordering | Where it was checked |
|---|---|---|
| GIFT-Eval | Leakage group first, in the order "No", "Yes", "N/A". Then mean `MASE_Rank` ascending. `MASE_Rank` is the per-configuration rank of `MASE[0.5]` (pandas `rank(method="average")`: since 2026-12-28 models with equal errors share the average rank; before, `method="first"`), computed over all result folders, then averaged over configurations. Only models with a `config.json` are displayed. | `app.py` (`init_leaderboard(overall_df, ..., sort_val=['Test Leak.', 'MASE_Rank'])`), `src/utils.py`, `src/populate.py` (inner merge with model info) |
| fev-bench | `win_rate` descending, on metric SQL (the first in `AVAILABLE_METRICS`). Default model types are pretrained, task-specific and statistical, with non-commercial models included and hidden models removed. Seasonal Naive fills failures and Chronos-Bolt fills leaked tasks. | Space `fev_pages/fev_bench.py`, `src/utils.py`; fev repo `scripts/generate_fev_bench_figures.py` (`SORT_COL = "win_rate"`) |
| TIME | `MASE (norm.)` ascending. This is the geometric mean, over (dataset, horizon), of each model's mean MASE divided by Seasonal Naive's. | Space `src/leaderboard.py` (`get_overall_leaderboard`), `src/tab.py` (`metric="MASE"`), `src/utils.py` |
| BOOM | `Rank` ascending in `BOOM_leaderboard.csv`. | Space `app.py` |
| TS-Arena | The API `rank` field, which covers both tracks. Only reference-track entries are kept, because TS-Arena runs those itself. | `https://ts-arena.live/api/v1/models/arena-scores` |
| CREF | "Live" mode (`v1/leaderboard/latest.json`), overall board, MASE `skill_score` descending, missing scores last. | Space `cref/controls.py` (`default="mase"`, `default="release"`), `cref/views.py` |
| Impermanent | The order of the summary table embedded in the page. | `https://impermanent.timecopilot.dev/` (`DATA.summary`) |
| CAFE (FE part) | `FE` descending among ranked rows. | `board.json` in the Forgis CAFE Space |

## Known effects of following each source's ordering

- **GIFT-Eval places every leakage-flagged model after every model without the flag.** A flagged model can therefore never be above an unflagged one on this source.
- **fev-bench's win rate depends on which models are included.** We reproduce the site's default selection, so it matches what readers see there.
- **TIME has no summary file.** Its ordering must be recomputed from per-model `metrics.npz` files.

## Model identity

Two source entries count as the same model only with evidence:

- the same weights repository, as published by the sources: GIFT-Eval `model_link`, fev-bench `url`, TS-Arena `readable_id`, CAFE `weights`, CREF `url`, TIME `url`;
- or the same name with an explicit version and size, for sources that publish no link (BOOM, some TS-Arena entries);
- or, for Impermanent, the version read from its code (also fev-bench's FlowState, whose code loads version r1.1). Impermanent's forecasts use `amazon/chronos-2` and `google/timesfm-2.5-200m-pytorch`, and for the other models the defaults of timecopilot 0.0.28: `Datadog/Toto-Open-Base-1.0`, `Salesforce/moirai-1.0-R-large`, `NX-AI/TiRex` and `ibm-research/flowstate`.

A repository can hold several versions of a model, with different weights. They are separate models: FlowState r1.0 and r1.1 share a repository, and GIFT-Eval's notebook says which version each of its entries ran.

When a source contradicts itself, or does not state the version or size, the entry is left out and `data/aliases.csv` says why. As of 2026-12-20 these entries are left out:

| Source | Entry | Reason |
|---|---|---|
| GIFT-Eval | Moirai_small | It links Moirai-1.1-R large. |
| GIFT-Eval | VisionTS | Size not stated. |
| TS-Arena | visiontspp-base, visiontspp-large | Named VisionTS++, but they point to the original VisionTS repository. |
| BOOM | timer | Version not stated. |
| BOOM | visionts | Version and size not stated. |

Checkpoints made for one benchmark are separate models, because their weights differ: for example TiRex-2, TiRex-2-fevbench and the two TiRex-2 GIFT-Eval checkpoints. This is a provisional choice, to be confirmed with the maintainer.

The same weights released for a different framework are the same model: TimesFM 1.0 and 2.0 in JAX and PyTorch.
