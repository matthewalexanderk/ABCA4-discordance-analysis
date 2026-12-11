"""The label-permutation null.

See docs/analysis_spec.md, sections 7 and 8. It is descriptive. The
null is a variant-level permutation of the direction labels, which
preserves the class counts but not the clustering of labels within
positions or along the sequence, so it is a description and not a
test.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# numpy holds the scores and the labels.
import numpy as np

# joblib runs the permutations in parallel.
from joblib import Parallel, delayed

# Pooled metrics and the nested procedure of this package.
from abca4_discordance.evaluate import pooled_metrics
from abca4_discordance.nested import run_nested


def _one_run(X, y, groups, seed, run_kwargs):
    """Return the mean fold AUC and the pooled AUC of one run."""
    # One nested run, without inner parallelism.
    out = run_nested(X, y, groups, seed=seed, n_jobs=None, **run_kwargs)
    scores = out["oof_scores"]
    # The pooled AUC needs a score for every variant.
    pooled = (
        pooled_metrics(y, scores)["pooled_auc"]
        if not np.isnan(scores).any()
        else float("nan")
    )
    return float(out["folds"]["auc"].mean()), float(pooled)


def permutation_null(
    X, y, groups, n_permutations=100, seed=42, n_jobs=1, **run_kwargs
) -> dict:
    """Locate the observed AUC within a label-permutation distribution.

    Each permutation shuffles the direction labels among the variants,
    keeping the class counts, with the same folds seed and settings.
    ``fraction_at_or_above`` is the share of permuted runs whose value
    is at least the observed one (with the observed run counted once).
    """
    # Observed result with the true labels.
    y = np.asarray(y)
    observed = _one_run(X, y, groups, seed, run_kwargs)
    # Permuted label vectors, drawn with a seeded generator.
    rng = np.random.default_rng(seed)
    permuted = [rng.permutation(y) for _ in range(n_permutations)]
    # One nested run per permutation, in parallel.
    null = Parallel(n_jobs=n_jobs)(
        delayed(_one_run)(X, labels, groups, seed, run_kwargs)
        for labels in permuted
    )
    return _summarise_null(observed, np.array(null, dtype=float))


def _summarise_null(observed, null) -> dict:
    """Locate the observed pair of AUCs within a null distribution."""
    # The observed values and the raw null draws.
    result = {
        "observed_mean_fold_auc": observed[0],
        "observed_pooled_auc": observed[1],
        "null": null,
    }
    for j, name in enumerate(("mean_fold_auc", "pooled_auc")):
        # Null values for this metric, without undefined draws.
        values = null[:, j][~np.isnan(null[:, j])]
        # Share of draws at least as large as observed (observed
        # counted once).
        result[f"fraction_at_or_above_{name}"] = float(
            (1 + (values >= observed[j]).sum()) / (1 + len(values))
        )
        result[f"null_median_{name}"] = float(np.median(values))
        result[f"null_p95_{name}"] = float(np.percentile(values, 95))
    return result
