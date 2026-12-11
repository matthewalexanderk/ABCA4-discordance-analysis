"""Label-free column filters, refitted inside every training set.

Both filters ignore the outcome: ``fit`` accepts ``y`` only so that the
objects fit into a scikit-learn ``Pipeline``. Neither reads it, so the
filters cannot leak labels (docs/analysis_spec.md section 6).
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# numpy does the correlation and linear-algebra work.
import numpy as np

# scikit-learn's base classes make the filters usable in a Pipeline.
from sklearn.base import BaseEstimator, TransformerMixin

# scikit-learn's validation helpers keep input handling standard.
from sklearn.utils.validation import check_is_fitted, validate_data

# A VIF above this value means exact collinearity up to rounding error,
# so the column is treated as having an infinite VIF
# (docs/analysis_spec.md section 6).
VIF_INFINITE = 1e8
# A true VIF is at least 1. A smaller value means the matrix inversion
# broke down numerically (exact collinearity returns values near
# -1e15), so it is also treated as infinite.
VIF_FLOOR = 1.0 - 1e-6


def _names(estimator, n_features: int) -> np.ndarray:
    """Return casefolded column names used only to break ties.

    Names come from a DataFrame when one was fitted; otherwise they are
    zero-padded indices, so that ties still resolve in a fixed order.
    """
    # Column names recorded by scikit-learn when fitted on a DataFrame.
    names = getattr(estimator, "feature_names_in_", None)
    # Without names, use zero-padded indices.
    if names is None:
        names = [f"x{i:06d}" for i in range(n_features)]
    # Casefold so that the order does not depend on letter case.
    return np.array([str(name).casefold() for name in names])


class CorrelationFilter(TransformerMixin, BaseEstimator):
    """Remove one column of each highly correlated pair.

    While any pair has ``|r| >= threshold``, take the pair with the
    largest ``|r|`` (ties by the casefolded names of the pair), remove
    the member with the larger mean absolute correlation with the other
    remaining columns (ties: the later casefolded name) and recompute.
    Processing the single worst pair first makes the result independent
    of column order, and only a member of a violating pair can ever be
    removed.
    """

    def __init__(self, threshold: float = 0.90):
        """Store the absolute-correlation threshold (inclusive)."""
        # Pairs at or above this absolute correlation are reduced.
        self.threshold = threshold

    def fit(self, X, y=None):
        """Choose the columns to keep from the training rows ``X``."""
        # Validate the input and convert it to floating point.
        X = validate_data(self, X, dtype=np.float64)
        # Casefolded names, used only to break ties.
        names = _names(self, X.shape[1])
        # Absolute correlation between every pair of columns.
        corr = np.abs(np.corrcoef(X, rowvar=False))
        # A constant column gives NaN; constants are dropped earlier.
        if not np.all(np.isfinite(corr)):
            raise ValueError(
                "non-finite correlation: drop constant columns first"
            )
        # A column is not compared with itself.
        np.fill_diagonal(corr, 0.0)
        # np.corrcoef is symmetric only up to floating-point error, and
        # after rounding the two triangles can disagree at a rounding
        # boundary. The search below reads the upper triangle, so the
        # matrix is symmetrised first; otherwise the worst pair can be
        # missing from it (found by a fold of a repeated split, where
        # min() of an empty list raised).
        corr = (corr + corr.T) / 2.0
        # Round so that tied correlations compare equal despite float
        # noise.
        corr = np.round(corr, 12)
        # Indices of the columns that are still kept.
        keep = list(range(X.shape[1]))
        # Remove one column of the worst pair until none violates.
        while len(keep) > 1:
            # Correlations among the remaining columns.
            sub = corr[np.ix_(keep, keep)]
            # The largest remaining correlation.
            worst = sub.max()
            # Stop when no pair reaches the threshold.
            if worst < self.threshold:
                break
            # All pairs that share the worst correlation, as sorted
            # name pairs.
            pairs = [
                tuple(sorted((names[keep[i]], names[keep[j]])))
                for i, j in zip(*np.where(np.triu(sub == worst, k=1)))
            ]
            # Resolve ties by the first pair in name order.
            first, second = min(pairs)
            # The two columns of that pair.
            members = [i for i in keep if names[i] in (first, second)]
            # Mean absolute correlation with the *other* remaining
            # columns.
            means = {i: corr[i, keep].sum() / (len(keep) - 1)
                     for i in members}
            # Drop the member with the larger mean (ties: later name).
            drop = max(members, key=lambda i: (means[i], names[i]))
            keep.remove(drop)
        # Boolean mask of the kept columns.
        self.support_ = np.zeros(X.shape[1], dtype=bool)
        self.support_[keep] = True
        return self

    def transform(self, X):
        """Return ``X`` restricted to the kept columns."""
        # The filter must have been fitted.
        check_is_fitted(self, "support_")
        # Validate the input against the fitted columns.
        X = validate_data(self, X, reset=False, dtype=np.float64)
        # Keep only the selected columns.
        return X[:, self.support_]

    def get_feature_names_out(self, input_features=None):
        """Return the names of the kept columns."""
        # The filter must have been fitted.
        check_is_fitted(self, "support_")
        # Names given, recorded at fit time, or generated.
        names = (
            np.asarray(input_features, dtype=object)
            if input_features is not None
            else (
                self.feature_names_in_
                if hasattr(self, "feature_names_in_")
                else np.array([f"x{i}" for i in range(len(self.support_))])
            )
        )
        # The names of the kept columns only.
        return np.asarray(names, dtype=object)[self.support_]


def variance_inflation_factors(X: np.ndarray) -> np.ndarray:
    """Return the VIF of every column of ``X``.

    The VIF is the diagonal of the inverse correlation matrix. If the
    matrix is singular, each column is regressed on the others by least
    squares and ``1 / (1 - R^2)`` is used, which is the definition of
    the VIF. A value that is not finite, above ``VIF_INFINITE`` or below
    ``VIF_FLOOR`` (a numerical breakdown, since a VIF is at least 1) is
    returned as ``inf``.
    """
    # Correlation matrix of the columns.
    corr = np.corrcoef(X, rowvar=False)
    try:
        # The VIFs are the diagonal of the inverse correlation matrix.
        vif = np.diag(np.linalg.inv(corr)).copy()
    except np.linalg.LinAlgError:
        # Singular matrix: regress each column on all the others.
        vif = np.empty(X.shape[1])
        # Standardised columns.
        Z = (X - X.mean(axis=0)) / X.std(axis=0)
        for j in range(X.shape[1]):
            # All columns except column j.
            others = np.delete(Z, j, axis=1)
            # Least-squares fit of column j on the others.
            beta, *_ = np.linalg.lstsq(others, Z[:, j], rcond=None)
            # Residual and the share of variance it leaves unexplained.
            resid = Z[:, j] - others @ beta
            unexplained = (resid @ resid) / (Z[:, j] @ Z[:, j])
            # VIF = 1 / (1 - R^2); the floor avoids dividing by zero.
            vif[j] = 1.0 / max(unexplained, 1e-300)
    # Values that are not finite or are numerically implausible.
    broken = ~np.isfinite(vif) | (vif > VIF_INFINITE) | (vif < VIF_FLOOR)
    # Treat them as infinite.
    vif[broken] = np.inf
    return vif


class VifFilter(TransformerMixin, BaseEstimator):
    """Remove columns until no VIF exceeds ``threshold``.

    While the largest VIF exceeds the threshold, remove the column with
    the highest VIF (ties and infinite values: the later casefolded
    name) and recalculate. This catches a column that is a combination
    of several others, which the pairwise filter cannot see.
    """

    def __init__(self, threshold: float = 10.0):
        """Store the VIF threshold (columns above it are removed)."""
        # Columns with a VIF above this value are removed.
        self.threshold = threshold

    def fit(self, X, y=None):
        """Choose the columns to keep from the training rows ``X``."""
        # Validate the input and convert it to floating point.
        X = validate_data(self, X, dtype=np.float64)
        # Casefolded names, used only to break ties.
        names = _names(self, X.shape[1])
        # Indices of the columns that are still kept.
        keep = list(range(X.shape[1]))
        # Remove the worst column until none exceeds the threshold.
        while len(keep) > 1:
            # VIFs of the remaining columns.
            vif = variance_inflation_factors(X[:, keep])
            # Stop when every VIF is within the threshold.
            if np.max(vif) <= self.threshold:
                break
            # Pair each VIF with its name and column index.
            ranked = [
                (vif[k], names[keep[k]], keep[k]) for k in range(len(keep))
            ]
            # Drop the highest VIF (ties: the later name).
            _, _, drop = max(ranked, key=lambda t: (t[0], t[1]))
            keep.remove(drop)
        # Boolean mask of the kept columns.
        self.support_ = np.zeros(X.shape[1], dtype=bool)
        self.support_[keep] = True
        return self

    def transform(self, X):
        """Return ``X`` restricted to the kept columns."""
        # The filter must have been fitted.
        check_is_fitted(self, "support_")
        # Validate the input against the fitted columns.
        X = validate_data(self, X, reset=False, dtype=np.float64)
        # Keep only the selected columns.
        return X[:, self.support_]

    def get_feature_names_out(self, input_features=None):
        """Return the names of the kept columns."""
        # The filter must have been fitted.
        check_is_fitted(self, "support_")
        # Names given, recorded at fit time, or generated.
        names = (
            np.asarray(input_features, dtype=object)
            if input_features is not None
            else (
                self.feature_names_in_
                if hasattr(self, "feature_names_in_")
                else np.array([f"x{i}" for i in range(len(self.support_))])
            )
        )
        # The names of the kept columns only.
        return np.asarray(names, dtype=object)[self.support_]
