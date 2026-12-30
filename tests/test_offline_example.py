"""Keep the browser example's public seed and integer scores tied to the independent fixture."""

import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'examples'))
from fixture import create
from queries import evaluate


class OfflineExampleTests(unittest.TestCase):
    def setUp(self):
        page = ROOT / 'skills' / 'rram-cim' / 'assets' / 'bit-demo.html'
        self.source = page.read_text(encoding='utf-8').split('<script>')[1].split('</script>')[0]

    def test_seed_image(self):
        fixture, _ = create(8, 123)
        public = re.search(r'const packedHex = "([0-9a-f]+)"', self.source)
        self.assertIsNotNone(public)
        self.assertEqual(bytes.fromhex(public.group(1)), fixture)

    @unittest.skipUnless(shutil.which('node'), 'Optional comparison needs Node.js')
    def test_javascript_matches_independent_scores(self):
        program = self.source.split('function redraw()')[0] + """
const results = []
for (const [address, bit] of [[-1,0], [65,3], [0,0], [32,7], [127,7]]) {
  const data = src.slice()
  if (address >= 0) data[address] ^= 1 << bit
  const weights = projection(data)
  results.push(Array.from({length:1024}, (_,i) => {
    const score = calc(data, weights, i >> 5, i % 32)
    return [score.id, score.list]
  }))
}
console.log(JSON.stringify(results))
"""
        actual = json.loads(subprocess.check_output(['node', '-'], input=program.encode(), timeout=30))
        self.assertEqual(len(actual), 5)
        for run, (addr, bit) in zip(actual, [(-1, 0), (65, 3), (0, 0), (32, 7), (127, 7)]):
            packed, _ = create(8, 123)
            if addr >= 0:
                packed[addr] ^= 1 << bit
            self.assertEqual(len(run), 1024)
            for i, prediction in enumerate(run):
                expected = evaluate(packed, 8, i)
                self.assertEqual(prediction, [expected['prediction'], expected['scores']])


if __name__ == '__main__':
    unittest.main()
