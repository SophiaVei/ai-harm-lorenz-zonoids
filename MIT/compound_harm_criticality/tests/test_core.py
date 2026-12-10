from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

import numpy as np


MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "analyze_compound_harms.py"
SPEC = importlib.util.spec_from_file_location("compound_core", MODULE_PATH)
CORE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(CORE)


class CompoundHarmCoreTests(unittest.TestCase):
    def test_threshold_identity_for_monotone_utility(self):
        ratings = np.array([[1, 2, 3, 4, 5, 3, 1, 2, 4, 1]])
        counts = CORE.build_threshold_counts(ratings)[0]
        utilities = np.array([0.0, 0.2, 0.7, 1.1, 2.0])
        increments = np.diff(utilities)
        direct_score = utilities[ratings - 1].sum()
        threshold_score = counts @ increments
        self.assertAlmostEqual(float(direct_score), float(threshold_score))

    def test_dominance(self):
        self.assertTrue(CORE.dominates(np.array([4, 3, 2, 1]), np.array([4, 2, 2, 0])))
        self.assertFalse(CORE.dominates(np.array([4, 0, 0, 0]), np.array([1, 1, 1, 1])))

    def test_exact_simplex_share(self):
        # A=(1,1,1,1), B=(3,3,3,0): A wins iff w5 > 2/3.
        # Under Dirichlet(1,1,1,1), P(w5 > 2/3)=(1/3)^3=1/27.
        difference = np.array([-2, -2, -2, 1])
        self.assertAlmostEqual(CORE.priority_share_a(difference), 1.0 / 27.0, places=10)

    def test_one_parameter_tipping_example(self):
        difference = np.array([-2, -2, -2, 1])
        root, _ = CORE.one_parameter_break_even(difference)
        self.assertAlmostEqual(root, 3.0)


if __name__ == "__main__":
    unittest.main()
