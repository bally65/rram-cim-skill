"""Cross-check the physical addressing and synthetic inference without EDA dependencies."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from fixture import create
from queries import TREES, demonstration, evaluate, tree_schedule


class PackedTests(unittest.TestCase):
    def test_logits(self):
        for d in (4, 5, 6, 7, 8):
            image, gold = create(d)
            for pair, y in enumerate(gold):
                report = evaluate(image, d, pair)
                self.assertEqual(y, report["prediction"])
                self.assertEqual({4: 2, 5: 4, 6: 4, 7: 6, 8: 2}[d], len(report["reads"]))
                self.assertTrue(1 <= len(report["probes"]) <= 20)

    def test_reversible_projection_bit(self):
        for d in (4, 5, 6, 7, 8):
            image, gold = create(d, 71)
            ex = demonstration(image, d)
            original = bytes(image)
            self.assertEqual(gold[ex["pair"]], ex["before"])
            self.assertNotEqual(ex["before"], ex["after"])
            for val, prediction in [(ex["changed"], ex["after"]), (ex["original"], ex["before"])]:
                image[ex["address"]] = val
                self.assertEqual(evaluate(image, d, ex["pair"])["prediction"], prediction)
            self.assertEqual(bytes(image), original)

    def test_invalid_image(self):
        with self.assertRaises(ValueError):
            evaluate(b"\x00", 4, 0)


class TreeTests(unittest.TestCase):
    def test_every_branch_has_a_valid_interval(self):
        def visit(t, lo, hi, depth, seen):
            if not t:
                self.assertEqual(lo, hi)
                return
            self.assertNotIn(t, seen)
            self.assertTrue(lo < t <= hi)
            self.assertLess(depth, 5)
            seen.add(t)
            miss, hit = tree[t]
            visit(miss, lo, t - 1, depth + 1, seen)
            visit(hit, t, hi, depth + 1, seen)

        for d, tree in TREES.items():
            seen = set()
            visit({4: 7, 5: 8, 6: 9, 7: 11, 8: 12}[d], 0, 2 * d, 0, seen)
            self.assertEqual(seen, set(range(1, 2 * d + 1)))

    def test_each_winning_position_and_all_ties(self):
        for d in (4, 5, 6, 7, 8):
            for value in range(2 * d + 1):
                tree_schedule([value] * 32, d)
                for position in range(32):
                    scores = [max(0, value - 1)] * 32
                    scores[position] = value
                    shots = tree_schedule(scores, d)
                    self.assertLessEqual(len(shots), 20)

    def test_same_choices_for_other_weight_images(self):
        for d in (4, 5, 6, 7, 8):
            image, gold = create(d, seed=215)
            for pair, label in enumerate(gold):
                self.assertEqual(label, evaluate(image, d, pair, tree=True)["prediction"])


class InputLegTests(unittest.TestCase):
    def test_input_bit_change(self):
        from queries import embedding_change

        for d in (6, 7, 8):
            a, gold = create(d, seed=123)
            demo = embedding_change(a, d)
            self.assertEqual(demo["before"], gold[demo["pair"]])
            self.assertNotEqual(demo["before"], demo["after"])
            self.assertEqual(demo["neighbour"], demo["address"] ^ 4)
            self.assertLess(demo["neighbour"], 8 * d)
