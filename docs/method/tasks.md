# Anomaly detection, classification and overall scores: method

Decided with the maintainer on 2026-12-20. Code: `pipeline/score.py`, `pipeline/export.py`.

## Method

Anomaly detection and classification use the same method as forecasting (`docs/method/forecasting.md`):

1. On each source, entries are taken in the source's own main ordering.
2. Only entries mapped to a foundation model count (`data/aliases.csv`; an empty `model_id` means left out).
3. When several entries of one source map to the same model, only the best-placed one counts. This happens when a source lists one model once per classifier head or per usage mode (for example Mantis+ScaledLR, Mantis+LR, Mantis+RF on TSC-FM, or CHARM (kNN) and CHARM (ZS) on TSB-AD).
4. Positions become 0-100 in equal steps (1st = 100, last = 0). The task score is the plain average over sources.
5. **Minimum sources: 1** in anomaly detection and classification (2 in forecasting). Each of these tasks has two sources and few models appear on both.

**Overall score:** plain average of the three task scores (one third each), only for models with a score in all three tasks. A forecasting score counts only when the model is ranked in forecasting (at least 2 sources).

## Main ordering of each source

| Task | Source | Ordering reproduced | Where it comes from |
|---|---|---|---|
| Anomaly detection | TSB-AD | TSB-AD-U (average VUS-PR on the univariate split), highest first; "-" counts as -1; equal values keep the file's order | The script in [`TSB-AD-updated.html`](https://github.com/TheDatumOrg/TSB-AD/blob/main/docs/static/leaderboard/TSB-AD-updated.html), which the [site](https://thedatumorg.github.io/TSB-AD/) embeds ("Methods are ranked by average VUS-PR") |
| Anomaly detection | CAFE | A score, highest first | `board.json` of the [CAFE Space](https://huggingface.co/spaces/Forgis/CAFE-leaderboard) |
| Classification | TSC-FM | Overall track, by the source's `rank` (average accuracy over 220 datasets, highest first) | `standardEntries` in the [leaderboard page](https://tsc-fm.github.io/leaderboard/) payload |
| Classification | CAFE | C score, highest first | `board.json` |

## Entries left out

TSB-AD marks each method as pretrained or not. Methods not marked pretrained are not foundation models. Among the pretrained ones:

| Entry | Reason |
|---|---|
| Time-RCD+MAFT (FT), TSPulse (FT), MOMENT (FT) | Fine-tuned per dataset |
| Syntropic | An ensemble of two statistical detectors and Time-RCD ([code](https://github.com/TheDatumOrg/TSB-AD/blob/main/TSB_AD/models/Syntropic.py)) |
| Syntropic-MP | Syntropic plus a matrix-profile score ([code](https://github.com/TheDatumOrg/TSB-AD/blob/main/TSB_AD/models/Syntropic_MP.py)); left out like Syntropic (maintainer decision, 2026-12-23) |
| TiFAD | The TiFAD model combined with statistical detectors calibrated on each series ([code](https://github.com/TheDatumOrg/TSB-AD/blob/main/TSB_AD/models/TiFAD.py)); its zero-shot entry, TiFAD (ZS), counts (maintainer decision, 2026-12-23) |
| TopoVoid-0.2B-Acoustic | Left out by the maintainer (2026-12-23). Its weights are released only in encrypted form, and no paper was found |
| SRSA | Multivariate only: it has no TSB-AD-U value, the column that orders this source, and would land last. No paper was found (2026-12-23). Pending a maintainer decision |
| OFA (One Fits All) | GPT-2 adapted per dataset, not a time series foundation model |

TSC-FM lists only foundation models (time series models with frozen features, and in-context models, including the tabular models TabICL and TabICLv2, which are counted like TabPFN-TS in forecasting).

## Model identity

| Source name | Model | Evidence |
|---|---|---|
| TSB-AD TimesFM | TimesFM-1.0 200M | `google/timesfm-1.0-200m-pytorch` in the TSB-AD code, the PyTorch release of the same weights |
| TSB-AD Chronos | Chronos-T5 Base | `model_size="base"` by default; `HP_list.py` does not change it |
| TSB-AD MOMENT (ZS) | MOMENT-1 Base | `AutonLab/MOMENT-1-base` in the code |
| TSB-AD CHARM | CHARM | C3 AI hosted API in the code; the same developer as on GIFT-Eval |
| TSB-AD Anlu | Anlu | `thu-sail-lab/Anlu` in the code |
| TSB-AD TiFAD (ZS) | TiFAD | `vilhess/patch-anomaly-detector` in the code |
| TSB-AD VETime | VETime (TSB-AD checkpoints) | `yyyang0/VETime_tsb-ad` in the code. These checkpoints differ from the general VETime release (`yyyang0/VETime-checkpoints`, other file sizes), so they are a separate entry |
| TSC-FM MOMENT+... | MOMENT-1 Base | Checkpoint URL on the board |
| TSC-FM NuTime+RF | NuTime | `microsoft/NuTime` checkpoint; CAFE links the author's repository `chenguolin/NuTime`, which points to the Microsoft one and holds the same checkpoint |
| CAFE ci-proto-submission-1 | ci-proto | CAFE lists the same weights revision (ee30313) as for its ci-proto entry; only the better-placed entry counts |

## Known effects

- No model appears on both anomaly detection sources, so every anomaly detection score comes from one source, and the first model of each source gets 100 (CHARM on TSB-AD, Kabosu-0.6M on CAFE).
- At present, every model with an overall score has its anomaly detection and classification scores from CAFE alone. Within CAFE, the three parts are strongly correlated.
- Taking the best-placed entry favors models listed with many heads on TSC-FM.
