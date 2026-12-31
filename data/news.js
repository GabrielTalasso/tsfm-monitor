// News items, in any order (the page sorts them by date, newest first).
// A script, not .json, so that the page also works when opened from disk.
//
// Each item:
//   type         one of: model, paper, benchmark, dataset, leaderboard
//   date         YYYY-MM-DD, the earliest public date found for the item
//   date_source  where that date comes from
//   title        short, plain text
//   description  one or two neutral sentences; the box shows at most 2 lines
//   url          the original page (paper, weights, leaderboard, dataset)
//   retrieved    YYYY-MM-DD, when the source was opened
//
// Curated by hand. Every value comes from a page that was opened on the
// retrieval date. Claims made by authors are reported as their claims.

window.NEWS_DATA = {
  "sample": false,
  "items": [
    {
      "type": "model",
      "date": "2026-12-01",
      "date_source": "Hugging Face repository creation (arXiv v1 of the paper: 2026-02-05)",
      "title": "HORAI",
      "description": "A 955M-parameter model from East China Normal University and Huawei that forecasts from past values, text and images.",
      "url": "https://huggingface.co/DecisionIntelligence/HORAI",
      "retrieved": "2026-12-30"
    },
    {
      "type": "model",
      "date": "2026-11-27",
      "date_source": "Hugging Face repository creation (announced by Amazon on 2026-12-04)",
      "title": "Chronos-3",
      "description": "Amazon's pretrained forecasting models in five sizes, from 25M to 1.5B parameters. Forecasts can also be steered with text.",
      "url": "https://huggingface.co/amazon/chronos-3-large",
      "retrieved": "2026-12-30"
    },
    {
      "type": "leaderboard",
      "date": "2026-10-09",
      "date_source": "Hugging Face Space and dataset creation (arXiv v1 of the paper: 2026-10-13)",
      "title": "GIFT-Eval-CTX",
      "description": "Salesforce tests whether forecasts improve when the method is told what will change, in 10,000 cases from 20 datasets. Salesforce also builds Moirai, which is ranked on it.",
      "url": "https://huggingface.co/spaces/Salesforce/GIFT-Eval-CTX",
      "retrieved": "2026-12-30"
    },
    {
      "type": "leaderboard",
      "date": "2026-12-28",
      "date_source": "commit in the GIFT-Eval Space",
      "title": "GIFT-Eval changes how it ranks ties",
      "description": "Models with exactly equal errors on a task now share the same rank. This moves a few models by one or two places.",
      "url": "https://huggingface.co/spaces/Salesforce/GIFT-Eval/commit/1bdbed001591fe2dccd578d34a7abb4caf82d496",
      "retrieved": "2026-12-29"
    },
    {
      "type": "model",
      "date": "2026-12-27",
      "date_source": "Hugging Face repository creation",
      "title": "TydFlow-1.0",
      "description": "Four pretrained forecasting models, from 18.9M to 315.7M parameters, by Guanqiao Chen. Weights and code are public.",
      "url": "https://huggingface.co/chenguanqiao55/TydFlow-1.0",
      "retrieved": "2026-12-29"
    },
    {
      "type": "model",
      "date": "2026-12-26",
      "date_source": "Hugging Face repository creation",
      "title": "TimeSSM-2",
      "description": "A 9.6M-parameter forecasting model by Yvann Vincent that reads a series together with related series and covariates.",
      "url": "https://huggingface.co/IUseAMouse/TimeSSM-2",
      "retrieved": "2026-12-29"
    },
    {
      "type": "leaderboard",
      "date": "2026-12-25",
      "date_source": "GitHub commit \"Publish the TSC-FM benchmark at https://tsc-fm.github.io/\"",
      "title": "TSC-FM moves to a new address",
      "description": "The classification leaderboard is now at tsc-fm.github.io. Its entries and scores did not change.",
      "url": "https://tsc-fm.github.io/leaderboard/",
      "retrieved": "2026-12-29"
    },
    {
      "type": "paper",
      "date": "2026-12-23",
      "date_source": "arXiv v1",
      "title": "Finding the Zeitgeist in Time Series Foundation Models",
      "description": "Studies what nine models represent internally, using sparse autoencoders. Its arXiv page says it was accepted at ICLR 2027.",
      "url": "https://arxiv.org/abs/2612.39630",
      "retrieved": "2026-12-29"
    },
    {
      "type": "model",
      "date": "2026-12-22",
      "date_source": "Hugging Face repository creation",
      "title": "Goia TS Anomalies Nano",
      "description": "A 1.2M-parameter model by gredio that finds anomalies in single series, trained on synthetic signals and real data.",
      "url": "https://huggingface.co/gredio/goia-ts-anomalies-nano-v0",
      "retrieved": "2026-12-29"
    },
    {
      "type": "paper",
      "date": "2026-12-21",
      "date_source": "arXiv v1",
      "title": "Deconstructing Time-Series Foundation Model: From Architecture to Attribution",
      "description": "Changes one design component of a small model at a time. The authors report that what helps depends on the task.",
      "url": "https://arxiv.org/abs/2612.35789",
      "retrieved": "2026-12-29"
    },
    {
      "type": "paper",
      "date": "2026-12-21",
      "date_source": "arXiv v1",
      "title": "Unlocking Prefix Sharing in Time Series Foundation Models",
      "description": "Presents a way to reuse the computation of a shared history across several forecasts, studied on 14 models.",
      "url": "https://arxiv.org/abs/2612.34053",
      "retrieved": "2026-12-29"
    },
    {
      "type": "leaderboard",
      "date": "2026-12-20",
      "date_source": "GitHub commit \"Mark ci-proto, Kabosu-0.6M, and TimeJEPA-EBM as verified\"",
      "title": "CAFE verifies three community submissions",
      "description": "The CAFE leaderboard marked ci-proto, Kabosu-0.6M and TimeJEPA-EBM as verified. CAFE is run by Forgis, which also builds Saturn, a model ranked on it.",
      "url": "https://huggingface.co/spaces/Forgis/CAFE-leaderboard",
      "retrieved": "2026-12-23"
    },
    {
      "type": "model",
      "date": "2026-12-18",
      "date_source": "Hugging Face repository creation",
      "title": "Chronos-3-Synth",
      "description": "Amazon published versions of the five Chronos-3 sizes trained only on synthetic series, with no real-world data.",
      "url": "https://huggingface.co/amazon/chronos-3-synth-large",
      "retrieved": "2026-12-23"
    },
    {
      "type": "model",
      "date": "2026-12-18",
      "date_source": "Hugging Face repository creation",
      "title": "MiMS-Mix-128M",
      "description": "A 128M-parameter forecasting model from Shandong University and others, pretrained with a masking method its authors propose. Its arXiv page says the paper was accepted at AAAI 2027.",
      "url": "https://huggingface.co/EINK/MiMS-Mix-128M",
      "retrieved": "2026-12-23"
    },
    {
      "type": "model",
      "date": "2026-12-18",
      "date_source": "Hugging Face repository creation (model card only)",
      "title": "NiTSFM",
      "description": "A forecasting model of about 300M parameters. Its model card says NIO developed it and that weights are not yet available.",
      "url": "https://huggingface.co/ytuing/NiTSFM",
      "retrieved": "2026-12-23"
    },
    {
      "type": "model",
      "date": "2026-12-17",
      "date_source": "Hugging Face repository creation",
      "title": "Kabosu-0.6M",
      "description": "A tiny encoder (0.6M parameters) for recordings of physical systems with any number of sensors, by Gruzver Romario Phocco Cáceres.",
      "url": "https://huggingface.co/Gruzver/Kabosu-0.6M",
      "retrieved": "2026-12-23"
    },
    {
      "type": "paper",
      "date": "2026-12-17",
      "date_source": "arXiv v3, whose comments field reads \"ICLR 2027\"",
      "title": "Scale-Invariant Training for Time Series Foundation Models",
      "description": "A paper by Stepka, Potosnak, Olivares and a co-author on training time series foundation models. Its arXiv entry lists it as an ICLR 2027 paper.",
      "url": "https://arxiv.org/abs/2610.07324",
      "retrieved": "2026-12-23"
    },
    {
      "type": "model",
      "date": "2026-12-15",
      "date_source": "Hugging Face repository creation",
      "title": "MIRA-1215",
      "description": "Microsoft updated MIRA, a model first built for medical data, that forecasts series sampled at regular or irregular times.",
      "url": "https://huggingface.co/MIRA-Mode/MIRA-1215",
      "retrieved": "2026-12-23"
    },
    {
      "type": "paper",
      "date": "2026-12-15",
      "date_source": "arXiv v1 (the PDF on forgis.com is dated 2026-12-09)",
      "title": "Saturn technical report",
      "description": "Forgis presents the CAFE benchmark and the Saturn models. The authors report that Saturn-10M and Saturn-20M take the two highest Elo ratings on CAFE, which Forgis runs.",
      "url": "https://arxiv.org/abs/2612.23735",
      "retrieved": "2026-12-23"
    },
    {
      "type": "model",
      "date": "2026-12-08",
      "date_source": "arXiv v1 of the paper",
      "title": "TS-ICL v2",
      "description": "EDF Lab released the second version of TS-ICL, a 39M-parameter model for forecasting, filling in missing values and classification.",
      "url": "https://huggingface.co/taharnbl/TS-ICL",
      "retrieved": "2026-12-23"
    },
    {
      "type": "model",
      "date": "2026-12-04",
      "date_source": "Hugging Face repository creation",
      "title": "Saturn",
      "description": "Forgis published three Saturn encoders (1M, 10M and 20M parameters) for recordings of physical systems. The weights are under CC BY-NC-SA 4.0, a non-commercial license.",
      "url": "https://huggingface.co/Forgis/saturn-20m",
      "retrieved": "2026-12-23"
    },
    {
      "type": "dataset",
      "date": "2026-12-04",
      "date_source": "Hugging Face dataset creation",
      "title": "CAFE 1.0 data",
      "description": "The processed data of the CAFE benchmark, with 46 datasets from physical systems (19 classification, 12 anomaly, 15 event forecasting), 5.7 GB. Licenses vary by dataset.",
      "url": "https://huggingface.co/datasets/Forgis/CAFE",
      "retrieved": "2026-12-23"
    },
    {
      "type": "paper",
      "date": "2026-09-17",
      "date_source": "OpenReview submission record created",
      "title": "Forecast or Recall? TimeCanary (ICLR 2027 submission)",
      "description": "Attributes training-data memorization in time series foundation models. The decision, released 2026-12-16, was not confirmed here.",
      "url": "https://openreview.net/forum?id=Gl8Neaqweo",
      "retrieved": "2026-12-23"
    },
    {
      "type": "paper",
      "date": "2026-09-17",
      "date_source": "OpenReview submission record created",
      "title": "Tabby-Pretrain (ICLR 2027 submission)",
      "description": "A recipe for continuable pretraining of time series foundation models. The decision, released 2026-12-16, was not confirmed here.",
      "url": "https://openreview.net/forum?id=d2lCxYVA94",
      "retrieved": "2026-12-23"
    },
    {
      "type": "paper",
      "date": "2026-09-17",
      "date_source": "OpenReview submission record created",
      "title": "Can TSFMs serve as simulators for process control? (ICLR 2027 submission)",
      "description": "Submitted to the datasets and benchmarks area. The decision, released 2026-12-16, was not confirmed here.",
      "url": "https://openreview.net/forum?id=Ne9IvjOtbY",
      "retrieved": "2026-12-23"
    },
    {
      "type": "paper",
      "date": "2026-09-16",
      "date_source": "OpenReview submission record created",
      "title": "TSFMAudit (ICLR 2027 submission)",
      "description": "Audits forecasting foundation models for data contamination, when evaluation data was seen in pretraining. The decision, released 2026-12-16, was not confirmed here.",
      "url": "https://openreview.net/forum?id=XXW67VWVM2",
      "retrieved": "2026-12-23"
    }
  ]
};
