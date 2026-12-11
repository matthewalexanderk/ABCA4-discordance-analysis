"""Inner cross-validation splitter with a defined fallback.

The fold plan is part of the model specification (docs/analysis_spec.md,
section 6).
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# numpy counts the classes in each validation fold.
import numpy as np

# scikit-learn supplies the grouped, stratified splitter and its base.
from sklearn.model_selection import BaseCrossValidator, StratifiedGroupKFold


class NotEvaluableError(RuntimeError):
    """Raised when no inner split gives every fold both classes.

    A wrapper catches this and records the outer fold as not evaluable,
    together with its counts. ``error_score`` is not used to hide it.
    """


class AdaptiveGroupKFold(BaseCrossValidator):
    """Grouped, stratified folds: five if feasible, otherwise three.

    Five folds are used when every validation fold holds at least
    ``min_per_class`` variants of each class; otherwise three folds are
    tried under the same rule; otherwise ``NotEvaluableError`` is
    raised.

    The number of folds is decided in ``get_n_splits``. ``GridSearchCV``
    calls ``get_n_splits`` before ``split`` and scikit-learn raises an
    error when the two disagree, so both methods read the same plan.
    """

    # ``GridSearchCV`` routes the position groups to ``split``.
    __metadata_request__split = {"groups": True}
    __metadata_request__get_n_splits = {"groups": True}

    def __init__(
        self,
        n_splits_first=5,
        n_splits_fallback=3,
        min_per_class=2,
        shuffle=True,
        random_state=42,
    ):
        """Store the fold counts, the class floor and the seed."""
        # Number of folds to try first and the fallback number.
        self.n_splits_first = n_splits_first
        self.n_splits_fallback = n_splits_fallback
        # Smallest allowed count of each class in a validation fold.
        self.min_per_class = min_per_class
        # Shuffling and the seed that makes it reproducible.
        self.shuffle = shuffle
        self.random_state = random_state

    def _plan(self, X, y, groups):
        """Return the chosen fold count and its list of splits."""
        # Labels as an array, and the classes present.
        y = np.asarray(y)
        classes = np.unique(y)
        # Record of why each fold count was rejected.
        tried = []
        # Try the first fold count, then the fallback.
        for k in (self.n_splits_first, self.n_splits_fallback):
            # Grouped folds need at least as many groups as folds.
            if len(np.unique(groups)) < k:
                tried.append((k, "fewer groups than folds"))
                continue
            # Stratified, grouped splitter with k folds.
            splitter = StratifiedGroupKFold(
                n_splits=k,
                shuffle=self.shuffle,
                random_state=self.random_state,
            )
            # All train and test index pairs.
            splits = list(splitter.split(X, y, groups))
            # Smallest class count in any validation fold.
            floor = min(
                int((y[test] == c).sum())
                for _, test in splits
                for c in classes
            )
            # Accept this fold count if the floor is met.
            if floor >= self.min_per_class:
                return k, splits
            # Otherwise note the reason and try the next count.
            tried.append((k, f"smallest class count in a fold is {floor}"))
        # Neither fold count worked.
        raise NotEvaluableError(
            f"no inner split with {self.min_per_class} of each class in "
            f"every validation fold: {tried}"
        )

    def get_n_splits(self, X=None, y=None, groups=None):
        """Return the number of folds the plan will use."""
        # Without data the first fold count is the nominal answer.
        if X is None or y is None or groups is None:
            return self.n_splits_first
        # With data, the plan decides.
        return self._plan(X, y, groups)[0]

    def split(self, X, y=None, groups=None):
        """Yield ``(train, test)`` index arrays from the plan."""
        # Labels and groups are needed to plan the folds.
        if y is None or groups is None:
            raise ValueError("y and groups are required")
        # Hand out the planned splits one by one.
        yield from self._plan(X, y, groups)[1]
