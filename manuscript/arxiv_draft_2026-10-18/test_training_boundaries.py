"""Bounded synthetic tests of frozen definitions; never fit project observations."""
from pathlib import Path
import sys
import unittest
from dataclasses import replace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'revision'))
from run_robustness import scientific_namespace
import numpy as np
import pandas as pd


class TrainingRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = scientific_namespace(ROOT)

    def data(self):
        rng = np.random.default_rng(17)
        y = np.tile([0, 0, 0, 1], 40)
        return pd.DataFrame({'a': rng.normal(size=160) + y,
                             'b': rng.normal(size=160),
                             'c': rng.normal(size=160)}), y, np.repeat(np.arange(80), 2)

    def test_complete_outer_search_ignores_held_out_inputs_and_labels(self):
        m = self.m
        X, y, groups = self.data()
        train, test = np.arange(120), np.arange(120, 160)
        settings = replace(m.DEFAULT, sizes=(1,), initial_multi=0, iterations=0)
        config = m.ModelConfig('L2', 1., 0., 'lbfgs')
        first = m.outer_fold(X, y, groups, train, test, settings, (config,))
        altered = X.copy()
        altered.loc[test, 'a'] = 1e6
        altered_y = y.copy()
        altered_y[test] = 1 - altered_y[test]
        second = m.outer_fold(altered, altered_y, groups, train, test, settings, (config,))
        self.assertEqual([(r['subset'], r['score']) for r in first['search']['rows']],
                         [(r['subset'], r['score']) for r in second['search']['rows']])
        for name in first['models']:
            self.assertEqual(first['models'][name]['choice']['subset'], second['models'][name]['choice']['subset'])
            np.testing.assert_array_equal(first['models'][name]['model'].estimator.coef_,
                                          second['models'][name]['model'].estimator.coef_)

    def test_higher_mi_wins_correlated_pair(self):
        m = self.m
        X, y, _ = self.data()
        X['b'] = X['a']
        state = m.prepare_training(X, y)
        state.scores.update(a=0.1, b=0.9)
        design = m.subset_design(state, ('a', 'b'))
        self.assertEqual(design.retained, ('b',))
        self.assertEqual(design.trace['a']['competing_feature'], 'b')

    def test_vif_removes_one_maximum_then_recalculates(self):
        m = self.m
        X, y, _ = self.data()
        state = m.prepare_training(X, y)
        state.scores.update(a=3., b=2., c=1.)
        with patch.object(m, 'variance_inflation', side_effect=[(np.array([11., 30., 12.]), False),
                                                               (np.ones(2), False)]) as vif:
            design = m.subset_design(state, ('a', 'b', 'c'))
        self.assertEqual(design.retained, ('a', 'c'))
        self.assertEqual(vif.call_count, 2)
        self.assertEqual([call.args[0].shape[1] for call in vif.call_args_list], [3, 2])

    def test_finite_proposal_exhaustion_is_deterministic(self):
        m = self.m
        args = (('a', 'b'), (1, 2), 10)
        first, _ = m.propose_masks(*args, np.random.default_rng(42), set(), m.DEFAULT)
        second, _ = m.propose_masks(*args, np.random.default_rng(42), set(), m.DEFAULT)
        self.assertEqual(first, second)
        self.assertEqual(set(first), {('a',), ('b',), ('a', 'b')})

    def test_ranked_refit_failure_is_recorded_before_next_candidate(self):
        m = self.m
        X, y, _ = self.data()
        config = m.ModelConfig('L2', 1., 0., 'lbfgs')
        rows = [dict(subset=(name,), config=config, score=score, valid=True)
                for name, score in [('a', .8), ('b', .7)]]
        sentinel = object()
        with patch.object(m, 'fit_candidate', side_effect=[m.FitFailure('synthetic'), sentinel]):
            result = m.refit_ranked({'rows': rows}, X, y)
        self.assertIs(result['model'], sentinel)
        self.assertEqual(result['choice']['subset'], ('b',))
        self.assertEqual(result['refit_failures'][0]['error'], 'synthetic')


if __name__ == '__main__':
    unittest.main()
