"""Write data/features.js, read by the Models page, from the curated CSV files.

Run from the repository root:  python3 -m pipeline.features

One row of the page is one release of data/releases.csv: a model, or the sizes of a
model published together. A release without a verified date is listed here too, but
not on the timeline. Its purpose and paper also come from there. The characteristics come from:
- data/models.csv, per model: parameters (a whole number, empty when not stated),
  parameters_source (where the number was read) and open_weights.
- data/features.csv, per release, curated by hand:
  - release: the name in data/releases.csv.
  - primary_task, architecture: one of the values in PRIMARY_TASKS and ARCHITECTURES
    below, or empty when the authors do not state it.
  - domain: one of the values in DOMAINS below: "General" when the authors present the model
    for series of any domain, otherwise the domain they built it for, or empty when unclear.
    Being tested on a domain, or partly trained with it, does not make a model specific.
  - architecture_detail: a few words, such as patch sizes or the base model, or empty.
  - synthetic_data: the pretraining data: one of the keys of SYNTHETIC below, or empty when
    the authors do not say.
  - training_points, training_series: the number of time points and of series in the
    training data, only when stated in that unit. The page sorts by the time points.
  - training_data: a few words with the amount as stated and the main datasets. It ends
    with "amount not stated" (or "total not stated", when only a part is) when the authors name the data and give no amount.
  - highlight: what the authors present as different, worded as their claim, or empty.
  - sources: the pages that were opened, separated by spaces.
  - retrieved: the date they were opened (YYYY-MM-DD).
  - type: what the network produces, one or more of TYPES, separated by "; ". A model trained to
    fill hidden parts but used to forecast is "Forecasting".
  - output: the form of what it produces, one or more of OUTPUTS, separated by "; ". "Distribution"
    covers parameters, intervals of values, sampled futures and tokens. output_detail: a few words.
  - max_context: the most past steps that the model reads per series, a whole number; the largest
    when sizes differ. Never a length that was only used in an evaluation.
  - context_kind: what that number means, one of the keys of CONTEXT. Required with a number.
    context_note: one sentence with what the reader must know about it, or empty.
  - series: one of SERIES. "Multivariate" only when the network uses the relations between series,
    not when it accepts several and reads each one alone. series_detail: a few words.
  - covariates: one of COVARIATES: extra series given to help the target. "No" when the official
    pages say so or show no input for them; covariates_detail then says which. Text or images as
    the only extra input: empty, with the detail.
  - io_sources, io_retrieved: the pages opened for these last columns, and the date.
"""
from __future__ import annotations

import csv
import json
import sys

from .common import DATA
from .export import OPEN_WEIGHTS
from .score import MIN_SOURCES

# In the order of the filters on the page. Their translations are in data/i18n/.
PRIMARY_TASKS = ["Forecasting", "Anomaly detection", "Classification", "Representation learning", "Several tasks"]
DOMAINS = ["General", "Finance", "Economics", "Demand and retail", "Energy", "Health",
           "Industry and physical systems", "IT monitoring", "Telecommunications"]
ARCHITECTURES = ["Transformer, encoder-only", "Transformer, decoder-only", "Transformer, encoder-decoder", "Transformer",
                 "State space or recurrent", "MLP or mixer", "Convolutional", "Hybrid", "Other"]

TYPES = ["Forecasting", "Reconstruction", "Classes or anomalies", "Embeddings"]
OUTPUTS = ["Single value", "Quantiles", "Distribution", "Class", "Anomaly score", "Embedding"]
CONTEXT = {
    "hard limit": "Longer series are cut to this length or read in parts.",
    "stated maximum": "The maximum that its authors or its configuration give.",
    "fixed": "The model always reads a window of this length.",
    "trained maximum": "The longest length used in training, not a stated limit.",
    "no fixed limit": "The model has no fixed limit.",
}
SERIES = ["Univariate", "Multivariate", "Varies by version"]
COVARIATES = ["Past and future", "Past only", "Only with an add-on", "No"]

SYNTHETIC = {"only": "Only synthetic", "partly": "Real and synthetic", "no": "Only real"}


def common_value(values: list) -> object:
    """The value that every size shares. "some" when only some sizes have open weights."""
    if len(set(values)) == 1:
        return values[0]
    return "some" if True in values else None


def listed(value: str | None) -> list[str]:
    return [item for item in (value or "").split("; ") if item]


def main() -> None:
    registry = {m["model_id"]: m for m in csv.DictReader(open(DATA / "models.csv"))}
    ranked = {r["model_id"] for task in MIN_SOURCES
              for r in csv.DictReader(open(DATA / "scores" / f"{task}.csv")) if r["ranked"] == "True"}
    features = {f["release"]: f for f in csv.DictReader(open(DATA / "features.csv"))}
    releases = list(csv.DictReader(open(DATA / "releases.csv")))

    errors = [f"features.csv: unknown release {name}" for name in features.keys() - {r["name"] for r in releases}]
    rows, covered = [], set()
    for r in releases:
        ids = r["model_ids"].split()
        covered.update(ids)
        if unknown := [i for i in ids if i not in registry]:
            errors.append(f"{r['name']}: unknown models {', '.join(unknown)}")
            continue
        f = features.get(r["name"], {})
        for field, allowed in (("primary_task", PRIMARY_TASKS), ("domain", DOMAINS),
                               ("architecture", ARCHITECTURES), ("synthetic_data", SYNTHETIC)):
            if f.get(field) and f[field] not in allowed:
                errors.append(f"{r['name']}: {field} is not one of the listed values: {f[field]}")
        for field, allowed in (("type", TYPES), ("output", OUTPUTS), ("context_kind", CONTEXT),
                               ("series", SERIES), ("covariates", COVARIATES)):
            if unknown := [v for v in listed(f.get(field)) if v not in allowed]:
                errors.append(f"{r['name']}: {field} is not one of the listed values: {', '.join(unknown)}")
        if bool(f.get("max_context")) != (f.get("context_kind") in CONTEXT.keys() - {"no fixed limit"}):
            errors.append(f"{r['name']}: max_context and context_kind do not match")
        orgs = sorted({registry[i]["organization"] for i in ids})
        org = orgs[0] if len(orgs) == 1 and not orgs[0].startswith("(") else None  # "(not stated by the source)"
        rows.append({
            "name": r["name"],
            "organization": org,
            "url": registry[r["page_model_id"]]["url"] or None,
            "date": r["date"] or None,
            "purpose": r["purpose"],
            "links": {"paper": f"https://arxiv.org/abs/{r['paper_arxiv']}" if r["paper_arxiv"] else None},
            "primary_task": f.get("primary_task") or None,
            "domain": f.get("domain") or None,
            "parameters": sorted({int(registry[i]["parameters"]) for i in ids if registry[i]["parameters"]}),
            "open_weights": common_value([OPEN_WEIGHTS[registry[i]["open_weights"]] for i in ids]),
            "architecture": f.get("architecture") or None,
            "architecture_detail": f.get("architecture_detail") or None,
            "types": listed(f.get("type")),
            "outputs": listed(f.get("output")),
            "output_detail": f.get("output_detail") or None,
            "max_context": int(f["max_context"]) if f.get("max_context") else None,
            "no_context_limit": f.get("context_kind") == "no fixed limit",
            "context_detail": [s for s in (CONTEXT.get(f.get("context_kind", "")), f.get("context_note")) if s],
            "series": f.get("series") or None,
            "series_detail": f.get("series_detail") or None,
            "covariates": f.get("covariates") or None,
            "covariates_detail": f.get("covariates_detail") or None,
            "training_mix": SYNTHETIC.get(f.get("synthetic_data", "")),
            "training_points": int(f["training_points"]) if f.get("training_points") else None,
            "training_data": f.get("training_data") or None,
            "training_amount": bool(f.get("training_data")) and not f["training_data"].endswith(("amount not stated", "total not stated")),
            "highlight": f.get("highlight") or None,
            "on_leaderboard": any(i in ranked for i in ids),
        })
    if errors:
        sys.exit("\n".join(errors))

    data = {"primary_tasks": PRIMARY_TASKS, "domains": DOMAINS, "architectures": ARCHITECTURES,
            "types": TYPES, "outputs": OUTPUTS, "series": SERIES, "covariates": COVARIATES,
            "training_mixes": list(SYNTHETIC.values()), "releases": rows}
    header = ("// Model characteristics, generated by `python3 -m pipeline.features` from data/releases.csv,\n"
              "// data/features.csv and data/models.csv. Do not edit by hand. A script, not .json, so that\n"
              "// the page also works when opened from disk.\n\n")
    (DATA / "features.js").write_text(header + "window.FEATURES_DATA = "
                                      + json.dumps(data, indent=2, ensure_ascii=False) + ";\n")
    print(f"{len(rows)} releases -> data/features.js")
    for label, names in {
        "No row in features.csv": [r["name"] for r in releases if r["name"] not in features],
        "No domain": [r["name"] for r in rows if not r["domain"]],
        "No size": [r["name"] for r in rows if not r["parameters"]],
        "No architecture": [r["name"] for r in rows if not r["architecture"]],
        "Nothing on training data": [r["name"] for r in rows if not (r["training_mix"] or r["training_data"])],
        "Models in no release": sorted(registry.keys() - covered),
    }.items():
        if names:
            print(f"{label} ({len(names)}): {', '.join(names)}")


if __name__ == "__main__":
    main()
