import sys
import unittest
from pathlib import Path

base = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(base / "skills" / "rram-cim" / "scripts"))
sys.path.insert(0, str(base / "examples"))
from cim_audit import energy, mapping, sizing, transitions
from fixture import create
from pulse_pair import cycle, evolve


class AuditTests(unittest.TestCase):
    def samples(self):
        return [dict(t_ns=t, v_V=2, i_mA=i) for t, i in [(0, 0), (2, -2), (5, 0)]]

    def checkpoints(self):
        return [
            dict(step=j, cell=str(k), target=str(x) if k == 0 and j else "", x=x)
            for j, vals in enumerate([[0, 1], [1, 1], [0, 1]])
            for k, x in enumerate(vals)
        ]

    def test_capacity(self):
        self.assertEqual(sizing(32, 6, 1536)["stored_image_bytes"], 96)
        self.assertFalse(sizing(32, 6, 1535)["raw_storage_fits"])

    def test_heldout_free(self):
        for d in (4, 5, 6):
            stream, gold = create(d)
            self.assertEqual(len(stream), d * 16)
            self.assertEqual(len(gold), 1024)
            self.assertTrue(all(0 <= x < 32 for x in gold))

    def test_energy_units_and_linear_interpolation(self):
        self.assertAlmostEqual(energy(self.samples(), 0, 5)["energy_pJ"], 10.0)
        self.assertAlmostEqual(energy(self.samples(), 1, 3.5)["energy_pJ"], 7.5)
        self.assertAlmostEqual(energy(self.samples(), 1, 3.5, "draw")["energy_pJ"], -7.5)

    def test_reject_short_or_nonmonotonic_traces(self):
        for rows in (self.samples()[:-1], self.samples()[::-1], self.samples() + self.samples()):
            with self.assertRaises(ValueError):
                energy(rows, 0, 5)

    def test_nonfinite(self):
        bad = self.samples()
        bad[1]["i_mA"] = float("nan")
        with self.assertRaises(ValueError):
            energy(bad, 0, 5)

    def test_roundtrip(self):
        self.assertTrue(transitions(self.checkpoints())["passed"])
        z = self.checkpoints()
        z[2]["x"] = 0
        self.assertFalse(transitions(z)["passed"])
        self.assertFalse(transitions(self.checkpoints()[:4])["passed"])

    def test_incomplete_coverage(self):
        with self.assertRaises(ValueError):
            transitions(self.checkpoints()[:-1])
        with self.assertRaises(ValueError):
            transitions(self.checkpoints(), expected_cells=3)

    def test_disturb(self):
        z = self.checkpoints()
        z[3]["x"] = 0.4
        out = transitions(z)
        self.assertEqual(out["neighbour_flips"], 2)
        self.assertFalse(out["passed"])

    def test_single_oxide_model(self):
        self.assertEqual(evolve(0.4, 0.2, 1000), 0.4)
        self.assertGreater(cycle([1, 0], 1, 1.60)[1], 0.99)
        self.assertLess(cycle([1, 0], 1, 0.8)[1], 0.1)
        with self.assertRaises(ValueError):
            evolve(-0.3, 0, 1)

    def test_mapping(self):
        rows = [dict(element=f"r{k}", address=0, bit=0, side=k, x_um=k + 10, y_um=2) for k in [0, 1]]
        self.assertEqual(mapping(rows)["addressed_bits"], 1)
        with self.assertRaises(ValueError):
            mapping(rows[:1])
        with self.assertRaises(ValueError):
            mapping(rows + rows)
        rows[0]["x_um"] = 11
        with self.assertRaises(ValueError):
            mapping(rows)


if __name__ == "__main__":
    unittest.main()
