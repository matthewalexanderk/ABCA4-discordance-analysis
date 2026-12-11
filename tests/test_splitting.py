"""Tests for the adaptive inner splitter."""
# numpy builds the synthetic data; pytest checks the errors.
import numpy as np
import pytest

# scikit-learn objects for the routing test.
from sklearn import set_config
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import (
    GridSearchCV,
    StratifiedGroupKFold,
    cross_validate,
)
from sklearn.pipeline import Pipeline

# The splitter under test and its error.
from abca4_discordance.splitting import AdaptiveGroupKFold, NotEvaluableError


def _data(n=200, positives=40, positions=150, seed=0):
    """Return features, labels and position groups of a toy data set."""
    # Seeded generator, labels with the requested number of positives.
    rng = np.random.default_rng(seed)
    y = np.zeros(n, dtype=int)
    y[:positives] = 1
    # Random position for every row, and four noise features.
    groups = rng.integers(0, positions, n)
    X = rng.normal(size=(n, 4))
    return X, y, groups


def test_five_folds_when_every_validation_fold_has_both_classes():
    """With enough positives the splitter uses five folds."""
    # Plenty of positives and many positions.
    X, y, groups = _data()
    splitter = AdaptiveGroupKFold()
    # The plan and the actual splits agree on five.
    assert splitter.get_n_splits(X, y, groups) == 5
    assert len(list(splitter.split(X, y, groups))) == 5


def test_falls_back_to_three_folds():
    """With few positives the splitter falls back to three folds."""
    # 7 positives: five folds cannot hold two in each validation fold,
    # but three folds can (a floor of two per fold needs at least six).
    X, y, groups = _data(n=120, positives=7, positions=100)
    splitter = AdaptiveGroupKFold(min_per_class=2)
    k = splitter.get_n_splits(X, y, groups)
    assert k == 3
    assert len(list(splitter.split(X, y, groups))) == 3


def test_not_evaluable_raises_dedicated_error():
    """Too few positives raise NotEvaluableError."""
    # Only three positives: no split can give two in each fold.
    X, y, groups = _data(n=60, positives=3, positions=50)
    # Planning the folds must raise the dedicated error.
    with pytest.raises(NotEvaluableError):
        AdaptiveGroupKFold().get_n_splits(X, y, groups)


def test_get_n_splits_agrees_with_split():
    """The announced number of folds equals the number produced."""
    # Data sets with 40, 12 and 8 positives.
    for positives in (40, 12, 8):
        X, y, groups = _data(n=150, positives=positives, positions=120)
        splitter = AdaptiveGroupKFold()
        # The announced number of folds, if the data can be split.
        try:
            k = splitter.get_n_splits(X, y, groups)
        except NotEvaluableError:
            # Nothing to compare when the data cannot be split.
            continue
        assert k == len(list(splitter.split(X, y, groups)))


def test_no_group_is_in_both_train_and_test():
    """A position never appears on both sides of a split."""
    # Toy data with position groups.
    X, y, groups = _data()
    # Check every split: no shared position.
    for train, test in AdaptiveGroupKFold().split(X, y, groups):
        assert not set(groups[train]) & set(groups[test])


def test_same_seed_gives_identical_splits():
    """Two splitters with the same seed give the same test folds."""
    # Toy data and two independent runs of the splitter.
    X, y, groups = _data()
    first = [t.tolist() for _, t in AdaptiveGroupKFold().split(X, y, groups)]
    second = [t.tolist() for _, t in AdaptiveGroupKFold().split(X, y, groups)]
    assert first == second


def test_groups_reach_the_inner_splitter_through_routing():
    """Metadata routing delivers the sliced groups to the splitter."""
    # In nested use only the outer training rows reach the inner
    # splitter, so a recording subclass can check the groups it receives
    # are sliced.
    seen = []

    class Recorder(AdaptiveGroupKFold):
        """Splitter that records the sizes of what it receives."""

        def split(self, X, y=None, groups=None):
            """Record the row and group counts, then split as usual."""
            # Note how many rows and groups arrive.
            seen.append((len(X), len(groups)))
            yield from super().split(X, y, groups)

    # Metadata routing is switched on only for this test.
    set_config(enable_metadata_routing=True)
    try:
        X, y, groups = _data()
        # Inner search with the recording splitter.
        inner = GridSearchCV(
            Pipeline([("clf", LogisticRegression(max_iter=500))]),
            {"clf__C": [0.1, 1.0]},
            scoring="roc_auc",
            cv=Recorder(),
        )
        # Outer cross-validation passes the groups down.
        cross_validate(
            inner,
            X,
            y,
            cv=StratifiedGroupKFold(5, shuffle=True, random_state=42),
            params={"groups": groups},
        )
    finally:
        # Restore the default setting.
        set_config(enable_metadata_routing=False)
    # The splitter was called, and always with sliced groups.
    assert seen, "the inner splitter was never called"
    assert all(
        n_rows == n_groups and n_rows < len(X) for n_rows, n_groups in seen
    )
