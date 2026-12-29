#!/usr/bin/env python3
"""Build deterministic synthetic binary tables. No corpus or application weights."""

import argparse
import random
from pathlib import Path


def cell_index(d, symbol, table, bit):
    """Map an embedding bit into the packed row, column group and lane."""
    if d == 8:
        return (8 * table + symbol // 4, symbol % 4, bit)
    if d == 7 and bit == 6:
        return (12 + table, symbol // 8, symbol % 8)
    if d == 4 or bit < 4:
        return (4 * table + symbol // 8, (symbol // 2) % 4, bit + 4 * (symbol % 2))
    extra = min(d - 4, 2)
    offset = symbol * extra + bit - 4
    return (8 + table * extra + offset // 32, offset // 8 % 4, offset % 8)


def create(d=4, seed=123):
    if d not in (4, 5, 6, 7, 8):
        raise ValueError("The reference pin mappings support d = 4 through 8")
    rng = random.Random(seed)
    u, z, p, q = [[rng.randrange(1 << d) for _ in range(32)] for _ in range(4)]
    image = bytearray(16 * d)
    slots = set()

    def assign(row, group, lane, value):
        key = (4 * row + group, lane)
        if not (0 <= lane < 8 and 0 <= group < 4 and 0 <= row < 4 * d) or key in slots:
            raise RuntimeError(f"Overlapping or invalid physical slot {key}")
        slots.add(key)
        image[key[0]] |= (value & 1) << lane

    for y in range(32):
        for i in range(d):
            for table, values in enumerate((u, z)):
                assign(*cell_index(d, y, table, i), values[y] >> i)
            assign(2 * d + i, y // 8, y % 8, p[y] >> i)
            assign(3 * d + i, y // 8, y % 8, q[y] >> i)
    if len(slots) != 128 * d:
        raise RuntimeError("Incomplete packing")
    # Independent integer reference. No encoded data path is used to form the gold file.
    golden = []
    for x in range(32):
        for t in range(32):
            losses = [(u[x] ^ p[y]).bit_count() + (z[t] ^ q[y]).bit_count() for y in range(32)]
            golden.append(losses.index(min(losses)))
    return image, golden


def export(root, d, seed):
    root.mkdir(exist_ok=True, parents=True)
    image, labels = create(d, seed)
    for label, words in [("image", image), ("pred", labels)]:
        (root / f"{label}.hex").write_text("".join(f"{x:02x}\n" for x in words))
    return image, labels


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--d", type=int, choices=(4, 5, 6, 7, 8), default=4)
    parser.add_argument("--seed", type=int, default=123)
    parser.add_argument("--out", type=Path, default=Path("build/fixture"))
    a = parser.parse_args()
    print(len(export(a.out, a.d, a.seed)[0]), "bytes")
