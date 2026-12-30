#!/usr/bin/env python3
"""Flip one logical weight and restore it in a 128-byte D=8 reference predictor.

The default synthetic image follows examples/fixture.py with seed 123.
This is an integer calculation. It does not simulate programming pulses or hardware faults.
"""

import argparse
import json
from pathlib import Path
import random


def example_image():
    """Generate the public fixture without a checkout, data file or external package."""
    rng = random.Random(123)
    image = bytearray(rng.randrange(256) for _ in range(64))
    for _ in range(2):
        columns = [rng.randrange(256) for _ in range(32)]
        for row in range(8):
            for start in range(0, 32, 8):
                image.append(sum(((columns[start + lane] >> row) & 1) << lane for lane in range(8)))
    return bytes(image)


def read_image(path):
    """A file ending in .hex contains whitespace-separated one-byte hex tokens."""
    data = Path(path).read_bytes()
    if Path(path).suffix.lower() == '.hex':
        tokens = data.split()
        if len(tokens) != 128 or any(
            len(s) not in (1, 2) or s.strip(b'0123456789abcdefABCDEF') for s in tokens
        ):
            raise ValueError('Expected 128 whitespace-separated hex bytes (00 to ff).')
        data = bytes(int(s, 16) for s in tokens)
    if len(data) != 128:
        raise ValueError('Expected a 128-byte D=8 packed image.')
    return data


def projections(data):
    """Recover one 16-bit vector for each output from the bit-sliced physical rows."""
    if len(data) != 128:
        raise ValueError('Expected 128 bytes.')
    return tuple(
        sum(((data[64 + 4 * row + y // 8] >> (y % 8)) & 1) << row for row in range(16))
        for y in range(32)
    )


def scores(data, outputs, x, z):
    query = data[x] | (data[32 + z] << 8)
    return [16 - (q ^ query).bit_count() for q in outputs]


def detail(data, x, z):
    out = projections(data)
    matches = scores(data, out, x, z)
    best = max(matches)
    ties = [y for y, n in enumerate(matches) if n == best]
    return dict(winner=ties[0], tied_for_first=ties, best=best, matches=matches)


def predictions(data):
    out = projections(data)
    result = []
    for x in range(32):
        for z in range(32):
            counts = scores(data, out, x, z)
            result.append(counts.index(max(counts)))
    return result


def trial(image, x=0, z=1, address=65, bit=3):
    if not all(type(n) is int and 0 <= n < bound
               for n, bound in ((x, 32), (z, 32), (address, 128), (bit, 8))):
        raise ValueError('Symbols must be 0..31, address 0..127, bit 0..7.')
    if len(image) != 128:
        raise ValueError('Expected a 128-byte D=8 packed image.')
    # Work only on this private in-memory copy. Even the supplied bytearray stays intact.
    data = bytearray(image)
    before = detail(data, x, z)
    original = predictions(data)
    data[address] ^= 1 << bit
    changed = detail(data, x, z)
    flipped = predictions(data)
    data[address] ^= 1 << bit
    restored = detail(data, x, z)
    if data != image or predictions(data) != original:
        raise RuntimeError('Restoration check failed.')
    changed_pairs = [[i // 32, i % 32] for i in range(1024) if original[i] != flipped[i]]
    return dict(
        scope='D=8 integer reference, no device timing or energy',
        pair=[x, z], address=address, bit=bit, table='UZPQ'[address // 32],
        symbol=(address % 32 if address < 64 else 8 * (address % 4) + bit),
        feature=(bit if address < 64 else (address % 32) // 4),
        before=before, changed=changed, restored=restored,
        winners=[v['winner'] for v in (before, changed, restored)],
        changed_contexts=len(changed_pairs), contexts=1024, changed_pairs=changed_pairs,
        all_bytes_restored=True, all_predictions_restored=True,
    )


def describe(report, zh=False):
    def say(en, tw):
        return tw if zh else en

    print(say('Synthetic seed 123', '合成權重，種子 123') if report['synthetic']
          else say('User-provided packed image', '自備的 128 B 權重'))
    print(say('Input', '輸入'), report['pair'], '|', say('Byte', '位元組位址'), report['address'],
          '|', say('bit', '位元'), report['bit'], '|',
          f"{report['table']}[{report['symbol']}]", say('feature', '特徵'), report['feature'])
    for key, label in [('before', '原始'), ('changed', '翻轉'), ('restored', '還原')]:
        s = report[key]
        print(say(key, label), s['winner'], '|', say('matches', '相同位元'), f"{s['best']}/16",
              '|', say('top IDs', '最高分編號'), s['tied_for_first'])
    print(say('Changed predictions', '改變的預測'), f"{report['changed_contexts']}/1024")
    print(say('Ties use the lowest ID. All 128 bytes and 1,024 predictions were restored.',
              '同分取最小編號。已核對還原後的 128 B 和全部 1,024 組預測。'))
    print(say('Integer reference only. No physical writes, timing or energy estimates.',
              '這是整數模型，未對實體元件寫入，也未估算速度或耗電。'))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pair', nargs=2, type=int, metavar=('X', 'Z'), default=[0, 1],
                   help='Two input IDs, each 0 through 31')
    p.add_argument('--address', type=int, default=65, help='Byte address 0 through 127')
    p.add_argument('--bit', type=int, default=3, help='Bit 0 through 7, least significant first')
    p.add_argument('--image', type=Path, help='Optional binary or .hex file in D=8 hardware order')
    p.add_argument('--json', action='store_true', help='Show per-symbol scores and changed contexts')
    p.add_argument('--lang', choices=('en', 'zh-TW'), default='en')
    a = p.parse_args()
    try:
        data = example_image() if a.image is None else read_image(a.image)
        report = trial(data, *a.pair, a.address, a.bit)
    except (ValueError, OSError) as err:
        p.error(str(err))
    report['synthetic'] = a.image is None
    if a.json:
        print(json.dumps(report, indent=2))
    else:
        describe(report, zh=a.lang == 'zh-TW')


if __name__ == '__main__':
    main()
