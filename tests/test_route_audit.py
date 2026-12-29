import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "rram-cim" / "scripts"))
from route_audit import check_map, read_drc, read_timing


class RouteTests(unittest.TestCase):
    report = """early estimate (VIOLATED)
[INFO RCX-0443] extracted
period_min = 20.79
worst slack max 11.20
worst slack min 0.735
"""

    def test_geometry(self):
        self.assertEqual(
            read_drc(io.StringIO("<report-database><items><item/></items></report-database>")), 1
        )
        with self.assertRaises(ValueError):
            read_drc(io.StringIO("<report-database/>"))

    def test_timing(self):
        self.assertTrue(read_timing(self.report)["limits_clear"])
        self.assertFalse(read_timing(self.report + "cap (VIOLATED)")["limits_clear"])
        self.assertFalse(read_timing(self.report.replace("0.735", "-0.1"))["limits_clear"])
        for s in ("", self.report.split("worst slack min")[0], self.report.replace("RCX", "PLACE")):
            with self.assertRaises(ValueError):
                read_timing(s)

    def test_dropped_or_crossed_cells(self):
        rows = [
            dict(
                address=i * 4 + j % 4,
                bit=j // 4,
                row=i,
                column=j,
                side=k,
                element=f"am_r{i}_{j}_{k}",
                plate=f"am_sl{2 * i + k}",
                x_um=j * 2 + k,
                y_um=i,
            )
            for i in range(16)
            for j in range(32)
            for k in (0, 1)
        ]
        self.assertEqual(check_map(rows, 4)["devices"], 1024)
        with self.assertRaises(ValueError):
            check_map(rows[2:], 4)
        rows[0]["plate"], rows[1]["plate"] = rows[1]["plate"], rows[0]["plate"]
        with self.assertRaises(ValueError):
            check_map(rows, 4)


class SingleTests(unittest.TestCase):
    def test_complete_map(self):
        from cim_audit import sizing

        for d in (6, 7, 8):
            n = 64 * (3 * d + 1)
            q = sizing(32, d, n, single=True)
            self.assertEqual(q["reference_devices"], 64)
            self.assertEqual(q["devices_in_image"], n)
            self.assertEqual(q["unallocated_or_shortfall"], 0)
            self.assertFalse(sizing(32, d, n - 1, single=True)["raw_storage_fits"])
            r = []
            for i in range(3 * d + 1):
                for j in range(32):
                    for pol in (0, 1):
                        a = 2 * i + pol if i < d else 4 * d if i == d else i + d - 1
                        role = "input" if i < d else "reference" if i == d else "projection"
                        r.append(
                            dict(
                                address=a * 4 + j % 4,
                                physical_group=i * 4 + j % 4,
                                bit=j // 4,
                                row=i,
                                column=j,
                                side=pol,
                                role=role,
                                element=f"am_r{i}_{j}_{pol}",
                                plate=f"am_sl{2 * i + pol}",
                                x_um=2 * j + pol,
                                y_um=i,
                            )
                        )
            self.assertEqual(check_map(r, d)["addressed_bits"], 128 * d)
            with self.assertRaises(ValueError):
                check_map(r[:-1], d)
            r[0]["role"] = "reference"
            with self.assertRaises(ValueError):
                check_map(r, d)
