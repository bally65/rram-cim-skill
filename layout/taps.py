"""Rebuild filler strips and spread well/substrate taps on the legal 0.46-um sites."""

import re
import sys
from collections import defaultdict
from pathlib import Path

from edge_tap import finish

n = Path(sys.argv[1])
s = (n / "fill.def").read_text()
a, b = s.split("END COMPONENTS", 1)
p = re.compile(
    r"^    - FILLER_(\d+)_(\d+) sky130_fd_sc_hd__fill_(\d+) \+ SOURCE DIST \+ PLACED \( (\d+) (\d+) \) (\w+) ;\n",
    re.M,
)
f = defaultdict(set)
meta = {}
for r, t, q, x, y, side in p.findall(a):
    r, t, q, x, y = map(int, [r, t, q, x, y])
    assert x == 2760 + t * 460 and y == 2720 + r * 2720
    f[r].update(range(t, t + q))
    meta[r] = (y, side)
assert len(f) >= 30 and len(p.findall(a)) == a.count(" FILLER_")
a = p.sub("", a)
count = 0
loc = []
for r in sorted(f):
    y, side = meta[r]
    use = f[r]
    pos = set()
    # use tap sites throughout, staggering between rows. Prefer interior sites of each gap.
    for want in range(7 + r % 2 * 14, 338, 30):
        pool = [x for x in use if x not in pos and abs(x - want) < 20]
        if pool:
            t = min(
                pool, key=lambda x: abs(x - want) + 3 * (x - 1 not in use) + 3 * (x + 1 not in use)
            )
            pos.add(t)
    assert pos
    loc.extend((x, r) for x in pos)
    count += len(pos)
    while use:
        x = min(use)
        if x in pos:
            q = 1
            typ = "tapvpwrvgnd_1"
        else:
            q = next(q for q in [8, 4, 2, 1] if all(x + k in use - pos for k in range(q)))
            typ = "fill_" + str(q)
        use.difference_update(range(x, x + q))
        a += f"    - EXTRA_{r}_{x} sky130_fd_sc_hd__{typ} + SOURCE DIST + PLACED ( {2760 + 460 * x} {y} ) {side} ;\n"
num = len(re.findall(r"^    - ", a.split("COMPONENTS ")[-1], re.M))
a = re.sub(r"COMPONENTS \d+ ;", f"COMPONENTS {num} ;", a)
(n / "tapped.def").write_text(a + "END COMPONENTS" + b)
print(n, count, "initial taps", num, "cells before edge tap check")


finish(n)
