#!/usr/bin/env python3
"""Run the RTL using generated integer gold data. Requires iverilog and vvp."""

import argparse
import os
import subprocess
from pathlib import Path

from fixture import export
from queries import evaluate


def execute(d, seed, compact=False, tree=False):
    base = Path(__file__).resolve().parents[1]
    rtl = base / "rtl"
    root = base / "build" / (("tree" if tree else "small" if compact else "d") + str(d))
    image, labels = export(root, d, seed)
    tb = (
        (rtl / "tb.sv")
        .read_text()
        .replace("ROW_COUNT", str(4 * d))
        .replace("IMAGE_FILE", "image.hex")
        .replace("PRED_FILE", "pred.hex")
    )
    (root / "tb.sv").write_text(tb)
    (root / "ideal.sv").write_text(
        (rtl / "ideal.sv")
        .read_text()
        .replace("DEMO_D", str(d))
        .replace(
            "rwctrl #", "rwctrl_tree #" if tree else "rwctrl_compact #" if compact else "rwctrl #"
        )
    )
    binary = ["iverilog"]
    if os.getenv("IVL"):
        binary += ["-B", os.environ["IVL"]]
    subprocess.run(
        binary
        + [
            "-g2012",
            "-s",
            "tb",
            "-o",
            "demo.vvp",
            str(
                rtl
                / (
                    "tree_controller.sv"
                    if tree
                    else "compact_controller.sv"
                    if compact
                    else "controller.sv"
                )
            ),
            "ideal.sv",
            "tb.sv",
        ],
        cwd=root,
        check=True,
    )
    with (root / "run.log").open("w") as out:
        subprocess.run(
            ["vvp", "demo.vvp"], cwd=root, stdout=out, stderr=subprocess.STDOUT, check=True
        )
    text = (root / "run.log").read_text().splitlines()
    pairs = [line.split() for line in text if line.startswith("PAIR ")]
    rows = [line for line in text if line.startswith("PASS ")]
    if [int(p[1]) for p in pairs] != list(range(1024)) or len(rows) != 1:
        raise RuntimeError("Regression did not reach the end")
    for _, index, pred, cycles in pairs:
        ref = evaluate(image, d, int(index), tree)
        if int(pred) != labels[int(index)] or int(cycles) != ref["cycles"]:
            raise ValueError(f"Output or latency mismatch for pair {index}")
    print(f"d={d}", rows[0])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--d", type=int, nargs="+", choices=[4, 5, 6], default=[4, 5, 6])
    parser.add_argument("--seed", type=int, default=123)
    style = parser.add_mutually_exclusive_group()
    style.add_argument("--compact", action="store_true")
    style.add_argument("--tree", action="store_true")
    a = parser.parse_args()
    for width in a.d:
        execute(width, a.seed, a.compact, a.tree)
