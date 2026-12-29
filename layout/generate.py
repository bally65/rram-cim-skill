#!/usr/bin/env python3
"""Build a 4T2R research macro and its controller interface without private model data."""

import argparse
import csv
import json
import os
import shutil
from pathlib import Path

import gdstk as gd
import numpy as np

import azlayout
from channels import protect, open_rows
import bias
from assemble import prepare, check
from wrapper import generate, lefinfo, mk_lib, wrapper


def make(
    d, out, template=None, tech=None, gain=0.25, shift=-0.02, short=True, tree=False, guarded=False
):
    if d not in (4, 5, 6):
        raise ValueError("d must be 4, 5 or 6")
    if guarded and (d != 4 or tree or not template):
        raise ValueError("Use --guarded with --d 4 and --tt-def")
    if tree and (not template or not short):
        raise ValueError("Use --tree with --tt-def and the default macro height")
    name = "ram4" if d == 4 else ("slim" if short else "pack") + str(d)
    original = Path.cwd()
    out = out.resolve()
    if out.exists() and any(out.iterdir()):
        raise FileExistsError(f"Use an empty build directory: {out}")
    if template:
        template = template.resolve(strict=True)
    if tech:
        tech = tech.resolve(strict=True)
        if not all((tech / f).is_file() for f in ("klayout_drc.py", "flat.py")):
            raise FileNotFoundError("Expected klayout_drc.py and a configured Sky130 flat.py deck")
        if not Path(os.environ.get("MAGIC_TECH", "")).is_file():
            raise FileNotFoundError("Set MAGIC_TECH to an installed sky130A.tech file")
        os.environ["MAGIC_TECH"] = str(Path(os.environ["MAGIC_TECH"]).resolve())
    try:
        out.mkdir(parents=True, exist_ok=True)
        os.chdir(out)
        Path("cells").mkdir()
        Path("stage").mkdir()
        azlayout.GAIN_L = gain
        bias.SHIFT = shift
        bias.SHORT_RAILS = tree or guarded
        cell = prepare(d, name=name, reg=True, packed=d > 4, short=short and d > 4)
        info = json.loads(Path(f"cells/{name}.json").read_text())
        if template:
            text = template.read_text()
            if (
                len(
                    [
                        line
                        for line in text.splitlines()
                        if "ROW ROW_" in line
                        and " unithd 2760 " in line
                        and " DO 338 BY 1 STEP 460 0 ;" in line
                    ]
                )
                != 39
            ):
                raise ValueError("Expected the compatible 39-row, 338-site tile template")
            shutil.copy2(template, "tile.def")
            x = {4: 28.52, 5: 27.60, 6: 27.60}[d] if tree else 32.2
            generate(d, "shell", x=x, pad=4, name=name)
            if guarded:
                stage = Path("stage/shell")
                protect(stage, "full", 1, False)
                (stage / "profile").write_text("guarded4\n")
            if tree:
                stage = Path("stage/shell")
                protect(stage, "full" if d == 4 else "partial", 1, True)
                if d == 6:
                    open_rows(stage)
                (stage / "profile").write_text("tree" + str(d) + "\n")

            plan = Path("stage/shell/plan.json")
            plan.write_text(
                json.dumps(
                    dict(
                        json.loads(plan.read_text()),
                        gain_l=gain,
                        dac_shift=shift,
                        policy="tree" if tree else "binary",
                    ),
                    indent=2,
                )
            )
        else:
            stage = Path("stage/shell")
            stage.mkdir(parents=True)
            lefinfo(name, info, stage)
            mk_lib(name, info, stage)
            wrapper(name, info, d, stage)
        records = []
        for p in info["contacts"]:
            records.append(
                dict(
                    element=p["name"],
                    row=p["row"],
                    column=p["col"],
                    side=p["side"],
                    address=4 * p["row"] + p["col"] % 4,
                    bit=p["col"] // 4,
                    x_um=p["x"],
                    y_um=p["y"],
                )
            )
        if len(records) != 256 * d:
            raise ValueError("Missing electrode geometry")
        with open("electrodes.csv", "w", encoding="utf8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=records[0])
            writer.writeheader()
            writer.writerows(records)
        view = gd.read_gds(f"cells/{name}_ox.gds").top_level()[0]
        proposed = view.get_polygons(layer=201, datatype=0)
        if len(proposed) != len(records):
            raise ValueError("Incorrect overlay count")
        for layer in [69, 70]:
            conductor = view.get_polygons(layer=layer, datatype=20)
            if gd.boolean(proposed, conductor, "not", precision=0.001):
                raise ValueError("An oxide marker is outside its electrode")
        if gd.boolean(proposed, view.get_polygons(layer=69, datatype=44), "and", precision=0.001):
            raise ValueError("Found a conventional via at a proposed oxide")
        if tech:
            Path("tech").symlink_to(tech, target_is_directory=True)
            shutil.copy2(Path(__file__).with_name("extract.sh"), "extract.sh")
            if check(cell):
                raise RuntimeError("Open layout checks failed")
        result = dict(
            d=d,
            logical_bits=128 * d,
            physical_elements=len(records),
            macro=name,
            width_um=round(info["w"], 4),
            height_um=round(info["h"], 4),
            transistors=len(info["devices"]),
            shell_profile="tree" if tree else "guarded" if guarded else "base",
            gain_L_um=gain,
            dac_fraction_shift=shift,
            cmos_checks="passed" if tech else "not run",
            oxide_process="hypothetical",
            scope="macro only, full-chip interconnect not included",
        )
        Path("summary.json").write_text(json.dumps(result, indent=2) + "\n")
        return result
    finally:
        os.chdir(original)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Use Python with assertions enabled")
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--d", type=int, default=4, choices=(4, 5, 6))
    a.add_argument(
        "--tree",
        action="store_true",
        help="Use the alternate tree controller, word drivers and mirrored shell constraints",
    )
    a.add_argument(
        "--tall", action="store_true", help="Alternative macro height for packed variants"
    )
    a.add_argument(
        "--guarded",
        action="store_true",
        help="Four-feature compact shell with explicit row drivers and a second electrical repair pass",
    )
    a.add_argument("--tt-def", type=Path, help="User-supplied compatible one-tile floorplan file")
    a.add_argument("--tech", type=Path, help="Run local KLayout and Magic checks with your kit")
    a.add_argument(
        "--gain-length",
        type=float,
        default=0.25,
        help="Second inverter nMOS channel length in micrometres",
    )
    a.add_argument("--dac-shift", type=float, default=-0.02)
    arg = a.parse_args()
    if (
        arg.gain_length < 0.15
        or arg.gain_length > 0.35
        or not np.isclose(round(100 * arg.gain_length), arg.gain_length * 100, atol=1.0e-9, rtol=0)
    ):
        a.error("Use a gain length from 0.15 to 0.35 micrometres, multiples of 0.01")
    if not -0.04 <= arg.dac_shift <= 0.04:
        a.error("Use a fraction between -0.04 and +0.04")
    print(
        json.dumps(
            make(
                arg.d,
                arg.out,
                arg.tt_def,
                arg.tech,
                arg.gain_length,
                arg.dac_shift,
                not arg.tall,
                arg.tree,
                arg.guarded,
            ),
            indent=2,
        )
    )
