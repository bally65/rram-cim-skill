import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from fixture import create
from threshold_plan import optimize, plan


class Schedules(unittest.TestCase):
    def test_search_counts(self):
        data = create(6, 81)[0]
        result = optimize(data, 6)
        self.assertLessEqual(result["group_reads"], result["current_group_reads"])
        self.assertEqual(len(result["tree"]), 12)

    def test_ties_and_zero(self):
        result = plan([[0] * 32, [1] * 32, [0] * 31 + [1]], 1, 1)
        self.assertEqual(result["group_reads"], 9)

    def test_depth_and_range(self):
        for row, n, depth in [([2] * 32, 1, 1), ([0] * 31, 4, 3), ([1] * 32, 16, 4)]:
            with self.assertRaises(ValueError):
                plan([row], n, depth)
