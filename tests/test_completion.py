import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "rram-cim" / "scripts"))
from completion import find_completion


class CompletionTests(unittest.TestCase):
    def test_earlier_correct_symbol(self):
        rows = [(64, 0)] * 14 + [(197, 0), (69, 0), (69, 0)]
        result = find_completion(rows, 17, 5)
        self.assertTrue(result["expected"])
        self.assertEqual(-2, result["cycle_delta"])
        self.assertFalse(result["ok"])

    def test_later_symbol(self):
        result = find_completion([(64, 0)] * 18 + [(197, 0)], 17, 5)
        self.assertTrue(result["expected"])
        self.assertEqual(2, result["cycle_delta"])
        self.assertFalse(result["ok"])

    def test_on_time(self):
        result = find_completion([(64, 0)] * 16 + [(197, 0)], 17, 5)
        self.assertTrue(result["expected"] and result["ok"])

    def test_missing_erroneous_and_weak(self):
        self.assertFalse(find_completion([(69, 0)] * 17, 17, 5)["seen"])
        self.assertFalse(find_completion([(229, 0)], 1, 5)["valid"])
        self.assertFalse(find_completion([(197, 128)], 1, 5)["seen"])
        self.assertFalse(find_completion([(197, 16), (197, 0)], 2, 5)["ok"])
        with self.assertRaises(ValueError):
            find_completion([], 1, 5)
