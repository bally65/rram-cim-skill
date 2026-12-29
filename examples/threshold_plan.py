#!/usr/bin/env python3
"""Choose an exact score-search order by minimizing eight-lane group reads.

This offline helper uses the supplied image and integer reference. It never writes
RTL. Re-run logic and physical checks if you change the synthesized thresholds.
"""

import argparse
import json
from functools import lru_cache
from pathlib import Path

from fixture import create
from queries import evaluate, tree_schedule


def plan(scores, levels, depth=5):
    if not isinstance(depth, int) or depth < 1 or depth > levels or 2**depth < levels + 1:
        raise ValueError("Depth must accommodate every integer score")
    if not scores or any(
        len(row) != 32 or any(type(s) != int or not 0 <= s <= levels for s in row) for row in scores
    ):
        raise ValueError("Expected at least one 32-way bounded integer score vector")
    # Every visited internal node is a unique threshold. An unsuccessful probe
    # costs four reads. A successful probe stops at the earliest passing group.
    cost = [[0] * (levels + 1) for _ in range(levels + 1)]
    for row in scores:
        maximum = max(row)
        for t in range(1, levels + 1):
            groups = next((i // 8 + 1 for i, s in enumerate(row) if s >= t), 4)
            cost[t][maximum] += groups

    @lru_cache(None)
    def solve(lo, hi, h):
        if lo == hi:
            return 0, 0, {}
        if hi - lo + 1 > 2**h:
            return float("inf"), 0, {}
        best = None
        for cut in range(lo + 1, hi + 1):
            miss, left, tree_l = solve(lo, cut - 1, h - 1)
            hit, right, tree_r = solve(cut, hi, h - 1)
            price = sum(cost[cut][lo : hi + 1]) + miss + hit
            rank = (price, abs(2 * cut - lo - hi - 1), cut)
            if best is None or rank < best[0]:
                best = rank, (price, cut, {cut: (left, right), **tree_l, **tree_r})
        return best[1]

    total, root, tree = solve(0, levels, depth)
    if set(tree) != set(range(1, levels + 1)):
        raise ValueError("Lost a score boundary")
    observed = 0
    for vector in scores:
        cur = root
        winner = 0
        for _ in range(depth):
            first = next((i for i, s in enumerate(vector) if s >= cur), None)
            observed += 4 if first is None else 1 + first // 8
            if first is not None:
                winner = first
            cur = tree[cur][int(first is not None)]
            if not cur:
                break
        if cur or winner != vector.index(max(vector)):
            raise ValueError("Candidate tree failed its integer oracle")
    if observed != total:
        raise ValueError("Predicted and observed group counts differ")
    return dict(
        root=root, levels=levels, depth_cap=depth, tree=tree, group_reads=total, samples=len(scores)
    )


def optimize(image, d, depth=5):
    rows = [evaluate(image, d, i, tree=True) for i in range(1024)]
    scores = [r["scores"] for r in rows]
    result = plan(scores, 2 * d, depth)
    fixed = sum(len(tree_schedule(v, d)) for v in scores)
    overhead = sum(1 + 2 * len(r["reads"]) for r in rows)
    result.update(
        current_group_reads=fixed,
        mean_clocks=(2 * result["group_reads"] + overhead) / 1024,
        current_mean_clocks=(2 * fixed + overhead) / 1024,
    )
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--d", type=int, choices=(4, 5, 6, 7, 8), default=6)
    ap.add_argument("--depth", type=int, default=5)
    ap.add_argument("--seed", type=int, default=123)
    ap.add_argument(
        "--hex", type=Path, help="Optional packed image, one hexadecimal byte per token"
    )
    args = ap.parse_args()
    if args.hex:
        data = bytearray(int(t, 16) for t in args.hex.read_text().split())
    else:
        data = create(args.d, args.seed)[0]
    print(json.dumps(optimize(data, args.d, args.depth), indent=2))
