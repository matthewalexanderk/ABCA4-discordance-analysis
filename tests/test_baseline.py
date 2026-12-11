"""Tests for the baseline of the two tools against the labels."""
# numpy and pandas build the test data; pytest compares floats.
import numpy as np
import pandas as pd
import pytest

# The functions under test.
from abca4_discordance.baseline import am_three_way, tool_metrics, trivial_rows


def test_trivial_rows_match_the_class_counts():
    """Trivial classifiers have metrics fixed by the class counts."""
    # Nine pathogenic and one benign variant.
    y = np.array([1] * 9 + [0])
    rows = trivial_rows(y)
    # Calling everything pathogenic.
    assert rows.loc["all called pathogenic", "sensitivity"] == 1.0
    assert rows.loc["all called pathogenic", "specificity"] == 0.0
    assert rows.loc["all called pathogenic", "balanced_accuracy"] == 0.5
    assert rows.loc["all called pathogenic", "f1"] == pytest.approx(
        2 * 0.9 / (1 + 0.9)
    )
    # Calling everything benign.
    assert rows.loc["all called benign", "sensitivity"] == 0.0
    assert rows.loc["all called benign", "f1"] == 0.0
    assert rows.loc["all called benign", "ap"] == pytest.approx(0.9)


def test_perfect_tool():
    """A tool that is always right scores 1 on every metric."""
    # Perfect calls and perfectly ordered scores.
    y = np.array([1, 1, 0, 0])
    m = tool_metrics(y, np.array([1, 1, 0, 0]), np.array([0.9, 0.8, 0.2, 0.1]))
    assert m["sensitivity"] == m["specificity"] == m["auc"] == m["ap"] == 1.0


def test_three_way_bands_are_not_called_benign():
    """The ambiguous band is its own class, not benign."""
    # One score per band edge, with its label.
    frame = pd.DataFrame(
        {
            "am_score": [0.1, 0.34, 0.5, 0.564, 0.9],
            "Significance": [
                "Benign",
                "Benign",
                "Pathogenic",
                "Pathogenic",
                "Pathogenic",
            ],
        }
    )
    table = am_three_way(frame)
    # Counts per band.
    assert table.loc["below 0.34", "Benign"] == 1
    assert table.loc["0.34 to 0.564", "Benign"] == 1  # exactly 0.34
    assert table.loc["0.564 or above", "Pathogenic"] == 2
