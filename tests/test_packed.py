"""Cross-check the physical addressing and synthetic inference without EDA dependencies."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from fixture import create
from queries import demonstration, evaluate


class PackedTests(unittest.TestCase):
    def test_logits(self):
        for d in (4, 5, 6):
            image, gold = create(d)
            for pair, y in enumerate(gold):
                report = evaluate(image, d, pair)
                self.assertEqual(y, report["prediction"])
                self.assertEqual(2 if d == 4 else 4, len(report["reads"]))
                self.assertTrue(1 <= len(report["probes"]) <= 16)

    def test_reversible_projection_bit(self):
        for d in (4, 5, 6):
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
