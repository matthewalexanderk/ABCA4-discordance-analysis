"""Baseline performance of the two tools against the reference labels.

Pathogenic is always the positive class. This is a description of
agreement with reference labels on the labelled variants outside COSMIC,
VUS and gnomAD, not a ranking of the tools and not independent
accuracy: the labels may overlap with data used to develop or calibrate
AlphaMissense and some classifications used predictors.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# numpy and pandas hold the scores and the result tables.
import numpy as np
import pandas as pd

# Threshold metrics and the single-class-safe AUC and AP.
from abca4_discordance.evaluate import threshold_metrics
from abca4_discordance.metrics import safe_average_precision, safe_roc_auc

# The seven metrics reported for each tool.
METRICS = (
    "sensitivity",
    "specificity",
    "balanced_accuracy",
    "mcc",
    "f1",
    "auc",
    "ap",
)


def tool_metrics(y, call, score) -> dict:
    """Return the seven metrics of one tool (``y`` 1 = pathogenic)."""
    # Outcome as an array.
    y = np.asarray(y)
    # Threshold metrics of the tool's calls (a call is 0 or 1).
    m = threshold_metrics(y, np.asarray(call).astype(float), threshold=0.5)
    # Call-based metrics plus AUC and AP of the continuous score.
    return {
        "sensitivity": m["sensitivity"],
        "specificity": m["specificity"],
        "balanced_accuracy": m["balanced_accuracy"],
        "mcc": m["mcc"],
        "f1": m["f1"],
        "auc": safe_roc_auc(y, score),
        "ap": safe_average_precision(y, score),
    }


def labelled_tools(frame: pd.DataFrame) -> dict:
    """Return y and (call, score) for each tool.

    The ESM1b score is negated so that higher means more pathogenic.
    """
    # Outcome: 1 for variants labelled pathogenic.
    y = (frame["Significance"] == "Pathogenic").astype(int).to_numpy()
    return {
        "y": y,
        "AlphaMissense": (
            frame["am_call"].to_numpy(),
            frame["am_score"].to_numpy(),
        ),
        "ESM1b": (
            frame["esm_call"].to_numpy(),
            -frame["esm_score"].to_numpy(),
        ),
    }


def trivial_rows(y) -> pd.DataFrame:
    """Return the reference rows of the two trivial classifiers."""
    # Outcome as an array.
    y = np.asarray(y)
    rows = {}
    # Calling every variant pathogenic, and calling every one benign.
    for name, value in (
        ("all called pathogenic", 1),
        ("all called benign", 0),
    ):
        # A constant call.
        call = np.full(len(y), value)
        m = threshold_metrics(y, call.astype(float), threshold=0.5)
        # The MCC of a constant call has an undefined denominator and
        # is set to 0 by convention (docs/analysis_spec.md section 8);
        # the AUC of a constant score is 0.5 and AP equals the
        # prevalence.
        rows[name] = {
            "sensitivity": m["sensitivity"],
            "specificity": m["specificity"],
            "balanced_accuracy": m["balanced_accuracy"],
            "mcc": 0.0,
            "f1": m["f1"],
            "auc": 0.5,
            "ap": float(y.mean()),
        }
    return pd.DataFrame(rows).T


def clustered_ranges(frame: pd.DataFrame, n=1000, seed=42) -> pd.DataFrame:
    """Position-clustered bootstrap percentile ranges of every metric.

    Descriptive only; resamples positions with replacement. A resample
    that lacks a class gives NaN for the metrics it breaks and is not
    counted in the range (its number is reported).
    """
    # Seeded generator, so the ranges are reproducible.
    rng = np.random.default_rng(seed)
    # Rows belonging to each residue position.
    groups = frame["Position"].to_numpy()
    members = {g: np.flatnonzero(groups == g) for g in np.unique(groups)}
    keys = np.array(list(members))
    records = []
    for _ in range(n):
        # Draw positions with replacement and gather their rows.
        pick = rng.choice(keys, size=len(keys), replace=True)
        idx = np.concatenate([members[g] for g in pick])
        sample = frame.iloc[idx]
        # Metrics of both tools on the resample.
        tools = labelled_tools(sample)
        for tool in ("AlphaMissense", "ESM1b"):
            call, score = tools[tool]
            records.append(
                {"tool": tool, **tool_metrics(tools["y"], call, score)}
            )
    # One row per tool and draw.
    boot = pd.DataFrame(records)
    out = {}
    # Percentile range of each metric, ignoring undefined draws.
    for tool, sub in boot.groupby("tool"):
        for metric in METRICS:
            values = sub[metric].dropna()
            out[(tool, metric)] = {
                "p2.5": values.quantile(0.025),
                "median": values.median(),
                "p97.5": values.quantile(0.975),
                "n_nan": int(sub[metric].isna().sum()),
            }
    return pd.DataFrame(out).T


def am_three_way(frame: pd.DataFrame) -> pd.DataFrame:
    """AlphaMissense bands by label; ambiguous is not called benign."""
    # Bands from AlphaMissense's own classes (0.34 and 0.564).
    band = pd.cut(
        frame["am_score"],
        [-np.inf, 0.34, 0.564, np.inf],
        right=False,
        labels=["below 0.34", "0.34 to 0.564", "0.564 or above"],
    )
    # Counts of each label within each band.
    return pd.crosstab(band, frame["Significance"])


def by_source(frame: pd.DataFrame) -> pd.DataFrame:
    """Per-source counts and the point metrics of both tools."""
    # One row per source, filled below.
    rows = {}
    # One row per label source.
    for source, sub in frame.groupby("Source"):
        tools = labelled_tools(sub)
        # Counts of variants and of each label.
        row = {
            "n": len(sub),
            "pathogenic": int(tools["y"].sum()),
            "benign": int((1 - tools["y"]).sum()),
        }
        # Sensitivity and specificity of each tool's calls.
        for tool in ("AlphaMissense", "ESM1b"):
            call, _ = tools[tool]
            m = threshold_metrics(tools["y"], call.astype(float), 0.5)
            row[f"{tool} sensitivity"] = m["sensitivity"]
            row[f"{tool} specificity"] = m["specificity"]
        # Store the row under its source name.
        rows[source] = row
    # One row per source.
    return pd.DataFrame(rows).T
