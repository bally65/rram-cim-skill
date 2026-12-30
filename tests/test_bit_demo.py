"""Compare the portable example against the hardware fixture and independent bit decoder."""

import sys
import tempfile
import unittest
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "examples"))
sys.path.insert(0, str(root / "skills/rram-cim/scripts"))

import bit_demo as demo
from fixture import create
from queries import evaluate


class ExampleTests(unittest.TestCase):
    def test_seed_and_all_outputs(self):
        image, outputs = create(8, 123)
        self.assertEqual(demo.example_image(), image)
        self.assertEqual(demo.predictions(image), outputs)

    def test_flip_matches_independent_decoder(self):
        data, before = create(8, 123)
        original = bytes(data)
        r = demo.trial(data)
        self.assertEqual(data, original)
        self.assertEqual(r['winners'], [11, 15, 11])
        self.assertEqual(r['before']['tied_for_first'], [11, 15])
        self.assertEqual(r['changed']['tied_for_first'], [15])
        self.assertEqual(r['changed']['matches'][11], 11)
        self.assertEqual(r['changed_contexts'], 37)
        data[65] ^= 8
        after = [evaluate(data, 8, i)['prediction'] for i in range(1024)]
        self.assertEqual(r['changed_pairs'], [list(divmod(i, 32)) for i in range(1024) if before[i] != after[i]])

    def test_every_address_and_lane(self):
        image, _ = create(8, 222)
        for address in range(128):
            for bit in range(8):
                image[address] ^= 1 << bit
                x, z = address % 32, (address + bit) % 32
                if 32 <= address < 64:
                    z = address - 32
                self.assertEqual(demo.detail(image, x, z)['matches'],
                                 evaluate(image, 8, x * 32 + z)['scores'])
                image[address] ^= 1 << bit

    def test_no_change_is_valid(self):
        r = demo.trial(bytes(128), 0, 1, 127, 7)
        self.assertEqual(r['winners'], [0, 0, 0])
        self.assertEqual(r['changed_contexts'], 0)
        self.assertEqual((r['table'], r['symbol'], r['feature']), ('Q', 31, 7))

    def test_file_formats_stay_unchanged(self):
        data, _ = create(8, 87)
        with tempfile.TemporaryDirectory() as folder:
            for name, contents in [('example.bin', data), ('example.hex', data.hex(' ').encode())]:
                f = Path(folder) / name
                f.write_bytes(contents)
                loaded = demo.read_image(f)
                self.assertEqual(loaded, data)
                self.assertTrue(demo.trial(loaded, 3, 4, 32, 7)['all_predictions_restored'])
                self.assertEqual(f.read_bytes(), contents)
            f.write_bytes(b'gg ' * 128)
            with self.assertRaises(ValueError):
                demo.read_image(f)
            f.write_bytes(b'00 ' * 127)
            with self.assertRaises(ValueError):
                demo.read_image(f)

    def test_invalid_sizes_and_indices(self):
        for args in [(-1, 0, 1, 1), (0, 32, 1, 1), (0, 1, 128, 3), (0, 1, 0, 8)]:
            with self.assertRaises(ValueError):
                demo.trial(bytes(128), *args)
        for size in [0, 127, 129]:
            with self.assertRaises(ValueError):
                demo.trial(bytes(size))


if __name__ == '__main__':
    unittest.main()
