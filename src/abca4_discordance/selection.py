"""One-standard-error choice of the penalty strength.

The rule is part of the model specification (docs/analysis_spec.md,
section 6). ``GridSearchCV`` accepts a callable ``refit``: it receives
the ``cv_results_`` dictionary and must return the integer index of the
chosen candidate. This module supplies that callable.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# numpy holds the per-split score matrix.
import numpy as np


def one_se_index(cv_results: dict, param: str = "param_clf__C") -> int:
    """Return the strongest regularisation within one SE.

    The best candidate is the one with the highest mean inner score. Its
    standard error is the sample SD (ddof 1) of its per-split scores
    divided by sqrt(k). Among candidates whose mean score is at least
    the best mean minus that standard error, the smallest ``C`` is
    chosen; ties go to the first such candidate. A candidate with any
    NaN split score is treated as the worst. scikit-learn's
    ``std_test_score`` is a population SD (ddof 0) and is deliberately
    not used.
    """
    # Names of the per-split score columns, in split order.
    keys = sorted(
        (
            key
            for key in cv_results
            if key.startswith("split") and key.endswith("_test_score")
        ),
        key=lambda key: int(key[len("split"):-len("_test_score")]),
    )
    # Without per-split scores the rule cannot be applied.
    if not keys:
        raise ValueError("cv_results has no per-split test scores")
    # Matrix of scores: one row per candidate, one column per split.
    scores = np.column_stack(
        [np.asarray(cv_results[key], dtype=float) for key in keys]
    )
    # Number of inner splits.
    n_splits = scores.shape[1]
    # Candidates with no NaN split score.
    complete = ~np.isnan(scores).any(axis=1)
    # At least one candidate must be complete.
    if not complete.any():
        raise ValueError("every candidate has a NaN split score")
    # Mean score per candidate; incomplete candidates rank last.
    means = np.where(complete, scores.mean(axis=1), -np.inf)
    # The best candidate by mean score (first one on ties).
    best = int(np.argmax(means))
    # Standard error of the best candidate's mean score.
    if n_splits > 1:
        se = scores[best].std(ddof=1) / np.sqrt(n_splits)
    else:
        se = 0.0
    # Candidates within one standard error of the best mean.
    eligible = np.flatnonzero(means >= means[best] - se)
    # Penalty value of every candidate.
    penalty = np.asarray(cv_results[param], dtype=float)
    # The smallest penalty among the eligible candidates.
    return int(eligible[np.argmin(penalty[eligible])])
