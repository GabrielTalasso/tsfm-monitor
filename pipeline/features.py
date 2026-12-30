"""Write data/features.js, read by the Models page, from the curated CSV files.

Run from the repository root:  python3 -m pipeline.features

One row of the page is one release of data/releases.csv: a model, or the sizes of a
model published together. A release without a verified date is listed here too, but
not on the timeline. The characteristics come from:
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

SYNTHETIC = {"only": "Only synthetic", "partly": "Real and synthetic", "no": "Only real"}


def common_value(values: list) -> object:
    """The value that every size shares. "some" when only some sizes have open weights."""
    if len(set(values)) == 1:
        return values[0]
    return "some" if True in values else None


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
        orgs = sorted({registry[i]["organization"] for i in ids})
        org = orgs[0] if len(orgs) == 1 and not orgs[0].startswith("(") else None  # "(not stated by the source)"
        rows.append({
            "name": r["name"],
            "organization": org,
            "url": registry[r["page_model_id"]]["url"] or None,
            "date": r["date"] or None,
            "primary_task": f.get("primary_task") or None,
            "domain": f.get("domain") or None,
            "parameters": sorted({int(registry[i]["parameters"]) for i in ids if registry[i]["parameters"]}),
            "open_weights": common_value([OPEN_WEIGHTS[registry[i]["open_weights"]] for i in ids]),
            "architecture": f.get("architecture") or None,
            "architecture_detail": f.get("architecture_detail") or None,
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
