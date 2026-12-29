"""Generate and optionally simulate two nonlinear stateful oxide elements.
Ideal film drive is used to exercise the model independently of a foundry kit."""

import argparse
import sys
import subprocess
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "layout"))
from model import Spec, oxide, stepwave


def build(root, execute=True):
    root.mkdir(exist_ok=True, parents=True)
    p = Spec()
    # Independent sources here are voltages across the memory film.
    times = [0, 20, 660, 700, 1340, 1380, 2020, 2060, 2700, 2740, 3380, 3420, 4060, 4100]
    a = [0, -1.65, 0, 0, 0, -1.65, 0, 1.60, 0, -1.65, 0, 0, 0, 0]
    b = [0, -1.65, 0, 1.60, 0, -1.65, 0, 0, 0, -1.65, 0, 0.95, 0, 0]
    deck = "* Two-cell demonstration, ideal electrodes\n.option method=gear reltol=.0001\n"
    for j, values in enumerate((a, b)):
        pin = "side" + str(j)
        deck += stepwave(pin, list(zip(times, values)))
        deck += oxide(f"r{j}", pin, "0", p, 1 - j)
    deck += """.control
set wr_singlescale
set numdgt=11
tran 1n 4100n 0 1n
wrdata states.dat v(x_r0) v(x_r1)
quit
.endc
.end
"""
    (root / "pair.sp").write_text(deck)
    if execute:
        (root / "states.dat").unlink(missing_ok=True)
        with (root / "ngspice.log").open("w") as f:
            subprocess.run(["ngspice", "-b", "pair.sp"], cwd=root, stdout=f, stderr=f, check=True)
        data = np.loadtxt(root / "states.dat")
        if data.shape[1] != 3 or data[-1, 0] < 4.099e-6:
            raise ValueError("Incomplete waveform")
        for t, target in [(0, (1, 0)), (1360, (0, 1)), (2720, (1, 0)), (4090, (0, 0))]:
            x = [float(np.interp(t * 1e-9, data[:, 0], col)) for col in data[:, 1:].T]
            if any(abs(actual - expected) > 0.02 for actual, expected in zip(x, target)):
                raise ValueError((t, x, target))
            print(t, "ns", x)
        print("PASS one, zero, then insufficient SET voltage. Ideal drive only.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("build/pulse"))
    parser.add_argument("--deck-only", action="store_true")
    args = parser.parse_args()
    build(args.out, not args.deck_only)
