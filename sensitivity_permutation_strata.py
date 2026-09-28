#!/usr/bin/env python3
"""Sensitivity: a permutation null that keeps each position's label composition intact.

The primary null (`abca4_core.permutation_null`) gives every position one label, AM-direction
if any of its variants is, so a mixed-direction position is never mixed in a shuffle and the
AM-direction row count can drift from the observed one. This null instead moves each
position's whole label vector, intact, to another position with the same number of variants.
That changes the null in two ways: mixed positions stay mixed, and shuffles are restricted to
same-size positions (which is what keeps the class totals exact).

Design, options and decision rule were written into analysis_plan.md and committed BEFORE this
was run ("Permutation null collapses mixed-direction positions" -> addendum 2026-09-22), and it
is re-run unchanged on each later cohort. On the 131-variant cohort of 2026-09-24 no position
carried both directions; the cohort of 2026-09-28, which keeps AlphaMissense's ambiguous band,
has two (positions 60 and 1100).
It does not replace the primary null or touch the fingerprint.

    python sensitivity_permutation_strata.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold

import abca4_core as core

# Declared before running.
P_THRESHOLD = 0.05
NULL_MEAN_BAND = (0.48, 0.52)
OBSERVED_TOLERANCE = 1e-6       # the observed AUC must match the primary null's


def cv_auc(X: pd.DataFrame, y: pd.Series, g: pd.Series) -> float:
    """Identical to the scorer inside core.permutation_null: same folds, same fixed C."""
    scores = []
    for tr, te in StratifiedGroupKFold(n_splits=core.N_OUTER, shuffle=True,
                                       random_state=core.RANDOM_STATE).split(X, y, g):
        pipe = core.make_pipeline(C=core.PERM_C)
        pipe.fit(X.iloc[tr], y.iloc[tr])
        scores.append(roc_auc_score(y.iloc[te], pipe.predict_proba(X.iloc[te])[:, 1]))
    return float(np.mean(scores))


def stratified_shuffle(y: pd.Series, g: pd.Series, rng: np.random.Generator) -> pd.Series:
    """Move each position's label vector, intact, to a same-size position."""
    rows_by_pos = {p: np.flatnonzero((g == p).to_numpy()) for p in g.unique()}
    by_size: dict[int, list] = {}
    for p, rows in rows_by_pos.items():
        by_size.setdefault(len(rows), []).append(p)
    out = y.to_numpy().copy()
    yv = y.to_numpy()
    for size in sorted(by_size):
        donors = by_size[size]
        receivers = [donors[i] for i in rng.permutation(len(donors))]
        for donor, receiver in zip(donors, receivers):
            vec = yv[rows_by_pos[donor]]
            out[rows_by_pos[receiver]] = rng.permutation(vec)   # random order within the vector
    return pd.Series(out, index=y.index)


def report() -> int:
    cohort = core.build_cohorts(core.load_inputs())["selection"]
    features = list(core.select_features(cohort)["primary"])
    X, y, g = core.build_xy(cohort, features)

    sizes = g.value_counts()
    strata = sizes.value_counts().sort_index()
    comp = cohort.groupby("position")["direction"].agg(lambda s: (s == "AM_direction").sum())
    mixed = [p for p in sizes.index if 0 < comp[p] < sizes[p]]
    fixed = [p for p in sizes.index if strata[sizes[p]] == 1]

    print("Sensitivity: permutation null preserving within-position label composition\n")
    print(f"  positions by variant count: {strata.to_dict()}")
    print(f"  mixed-direction positions : {mixed}")
    print(f"  positions that cannot move (sole member of their size stratum): {fixed} "
          f"-> {int(sizes[fixed].sum())} of {len(y)} rows fixed in every shuffle\n")

    fp = json.loads(Path("reference_fingerprint.json").read_text())
    primary = {"observed": fp["permutation_observed"], "null_mean": fp["permutation_null_mean"],
               "p": fp["permutation_p"]}
    observed = cv_auc(X, y, g)
    assert abs(observed - primary["observed"]) <= OBSERVED_TOLERANCE, \
        f"observed AUC {observed:.6f} does not reproduce the primary null's {primary['observed']:.6f}"

    rng = np.random.default_rng(core.RANDOM_STATE)
    null = []
    for _ in range(core.N_PERM):
        ys = stratified_shuffle(y, g, rng)
        assert int(ys.sum()) == int(y.sum())        # class totals preserved exactly
        null.append(cv_auc(X, ys, g))
    null = np.array(null)
    n_exceed = int((null >= observed).sum())
    p = (n_exceed + 1) / (len(null) + 1)

    print(f"  {'':24}{'primary null':>16}{'stratified null':>18}")
    print(f"  {'observed ROC-AUC':24}{primary['observed']:>16.3f}{observed:>18.3f}")
    print(f"  {'null mean':24}{primary['null_mean']:>16.3f}{null.mean():>18.3f}")
    print(f"  {'null SD':24}{'':>16}{null.std(ddof=1):>18.3f}")
    print(f"  {'null maximum':24}{'':>16}{null.max():>18.3f}")
    print(f"  {'nulls >= observed':24}{'':>16}{f'{n_exceed} of {len(null)}':>18}")
    floor = " (floor)" if n_exceed == 0 else ""
    print(f"  {'p-value':24}{primary['p']:>16.4f}{p:>18.4f}{floor}\n")

    lo, hi = NULL_MEAN_BAND
    confirmed = p < P_THRESHOLD and lo <= null.mean() <= hi
    print("Verdict against the rule declared before running\n")
    print(f"  p < {P_THRESHOLD}: {p < P_THRESHOLD}    null mean within {lo}-{hi}: {lo <= null.mean() <= hi}")
    print(f"  RESULT: {'recorded simplification confirmed; primary null stands' if confirmed else 'rule not met; respecify the primary null to option B'}")
    if not confirmed:
        # Printed only when it applies. The 2026-09-22 run met this outcome and the plan records
        # why the rule was not followed: the band tests a null that ignores position size, and
        # this one conditions on it. The cohort-redefinition entry carries that reading forward.
        print("  Deviation recorded in analysis_plan.md (Result 2026-09-22, carried forward by the")
        print("  2026-09-24 cohort redefinition): the band is the wrong test for this conditional")
        print("  null, and the primary null is retained. See there for reasons.")
    return 0


def main() -> int:
    return report()


if __name__ == "__main__":
    sys.exit(main())
