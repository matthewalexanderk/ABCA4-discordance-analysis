"""The two bootstrap routes agree on a synthetic clustered data set.

Route 1 is ``evaluate.cluster_bootstrap``; route 2 is
``scipy.stats.bootstrap`` with the percentile method over position
identifiers. The agreement tolerance is fixed here before the
comparison: three times the Monte Carlo standard deviation of route 1's
2.5th percentile over 20 seeds, so that two correct implementations with
different random streams pass and a different method fails."""
# numpy builds the synthetic data and the generators.
import numpy as np

# scipy provides the second route.
from scipy import stats

# The package's pooled metric and cluster bootstrap.
from abca4_discordance import evaluate as E

# Number of bootstrap draws used by both routes.
N_DRAWS = 1000
# Seeds used to measure the Monte Carlo spread of route 1.
SPREAD_SEEDS = range(20)


def synthetic(seed: int = 0):
    """Return outcome, scores and cluster labels (60 clusters of 3)."""
    # Random generator for reproducible data.
    rng = np.random.default_rng(seed)
    # Cluster label of every row (three rows per cluster).
    groups = np.repeat(np.arange(60), 3)
    # Binary outcome with a cluster effect.
    y = (rng.random(60)[groups] + 0.3 * rng.random(180) > 0.6).astype(int)
    # Scores that carry some signal about the outcome.
    scores = y + rng.normal(0, 1.2, 180)
    # Return the three arrays.
    return y, scores, groups


def scipy_interval(y, scores, groups, seed):
    """Return scipy's percentile interval for the pooled AUC."""
    # Cluster identifiers are the resampled units.
    ids = np.unique(groups)
    # Rows of each cluster.
    rows = {g: np.flatnonzero(groups == g) for g in ids}

    def auc_of(drawn):
        """Pooled AUC over the rows of the drawn clusters."""
        # Rows at the drawn clusters, with multiplicity.
        take = np.concatenate([rows[g] for g in drawn])
        # A one-class draw has no AUC.
        if y[take].min() == y[take].max():
            return np.nan
        # Pooled AUC of the drawn rows.
        return E.pooled_metrics(y[take], scores[take])["pooled_auc"]

    # Percentile bootstrap with the same number of draws.
    res = stats.bootstrap((ids,), auc_of, vectorized=False,
                          n_resamples=N_DRAWS, method="percentile",
                          rng=np.random.default_rng(seed))
    # Return the lower and upper endpoints.
    return res.confidence_interval.low, res.confidence_interval.high


def test_routes_agree_within_monte_carlo_spread():
    """Both routes agree within the tolerance fixed in advance."""
    # Synthetic clustered data.
    y, scores, groups = synthetic()
    # Route 1 over several seeds measures the Monte Carlo spread.
    lows = [E.cluster_bootstrap(y, scores, groups, n=N_DRAWS,
                                seed=s)["auc"]["p2.5"]
            for s in SPREAD_SEEDS]
    highs = [E.cluster_bootstrap(y, scores, groups, n=N_DRAWS,
                                 seed=s)["auc"]["p97.5"]
             for s in SPREAD_SEEDS]
    # Tolerance fixed in advance: three standard deviations of the
    # spread.
    tol_low, tol_high = 3 * np.std(lows), 3 * np.std(highs)
    # Route 1 at the seed used in the analysis.
    ref = E.cluster_bootstrap(y, scores, groups, n=N_DRAWS, seed=42)["auc"]
    # Route 2 at the same seed.
    low, high = scipy_interval(y, scores, groups, seed=42)
    # The routes must agree within the tolerance.
    assert abs(low - ref["p2.5"]) <= tol_low
    assert abs(high - ref["p97.5"]) <= tol_high
