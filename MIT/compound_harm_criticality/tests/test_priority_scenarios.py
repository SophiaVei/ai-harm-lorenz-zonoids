from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

import numpy as np


MODULE_PATH = (
    Path(__file__).resolve().parents[1] / "scripts" / "analyze_priority_scenarios.py"
)
SPEC = importlib.util.spec_from_file_location("priority_scenarios", MODULE_PATH)
SCENARIOS = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(SCENARIOS)


class PriorityScenarioTests(unittest.TestCase):
    def test_scenarios_have_common_concentration_and_expected_means(self):
        expected = {
            "Uniform increments": [0.25, 0.25, 0.25, 0.25],
            "Breadth-oriented": [0.50, 0.20, 0.15, 0.15],
            "Severity gradient": [0.10, 0.20, 0.30, 0.40],
            "Catastrophic-oriented": [0.10, 0.10, 0.20, 0.60],
        }
        for name, alpha in SCENARIOS.SCENARIOS.items():
            self.assertAlmostEqual(float(alpha.sum()), 4.0)
            np.testing.assert_allclose(alpha / alpha.sum(), expected[name])

    def test_fractional_cutoff_ties_allocate_exact_top_k(self):
        counts = np.zeros((10, 4), dtype=float)
        acceptability = SCENARIOS.acceptability(
            counts,
            np.ones(4),
            draws=100,
            seed=1,
            top_fraction=0.20,
            chunk_size=25,
        )
        np.testing.assert_allclose(acceptability, np.full(10, 0.20))
        self.assertAlmostEqual(float(acceptability.sum()), 2.0)


if __name__ == "__main__":
    unittest.main()
