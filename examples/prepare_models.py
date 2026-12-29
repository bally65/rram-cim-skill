#!/usr/bin/env python3
"""Prepare local SKY130 MOS includes for the simplified, zero-mismatch experiment.

This helper only reads user-supplied inputs. It expects individual LOD, mismatch,
corner and PM3 device files in the layout described in docs/TRANSIENT.md.
"""

import argparse
import hashlib
import json
import re
from pathlib import Path

TYPES = ("nfet_01v8", "pfet_01v8", "nfet_01v8_lvt", "pfet_01v8_hvt")


def create(lod, sources, corner):
    inputs = {}

    def read(p):
        if not p.is_file():
            raise FileNotFoundError(p.name)
        raw = p.read_bytes()
        inputs[p.name] = hashlib.sha256(raw).hexdigest()
        return raw.decode("utf-8")

    def find(dev, ext):
        short = dev + "__" + ext + ".spice"
        found = [
            p / name
            for p in sources
            for name in ("sky130_fd_pr__" + short, short)
            if (p / name).is_file()
        ]
        if not found:
            raise FileNotFoundError(short)
        if any(p.read_bytes() != found[0].read_bytes() for p in found[1:]):
            raise ValueError("Conflicting library versions for " + short)
        return read(found[0])

    if corner not in ("tt", "ss", "ff"):
        raise ValueError("Unrecognized corner")
    # Unit parameters occur only in inactive local-mismatch terms in the reference
    # model revision. Per-device W and L come from the extracted transistor cards.
    data = read(lod) + "\n.param l=1 w=1 mult=1\n"
    for device in TYPES:
        for variant in ("mismatch.corner", corner + ".corner"):
            data += re.sub(r"^\.include.*", "", find(device, variant), flags=re.M) + "\n"
        raw = find(device, corner + ".pm3")
        first = raw.index(".subckt")
        models = raw.index(".model ")
        tail = raw.index(".ends")
        if not (first < models < tail):
            raise ValueError("Unsupported device structure")
        body = raw[models:tail]
        if not re.search(r"^\.model\s+sky130_fd_pr__" + device + r"__model(?:\.|\s)", body, re.M):
            raise ValueError("Unexpected model family for " + device)
        data += raw[:first] + "\n" + body + "\n"
    if re.search(r"^\s*\.(include|lib|control|end|subckt)\b", data, re.M | re.I):
        raise ValueError("An unsupported netlist directive remains in the model data")
    return data, inputs


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--lod", required=True, type=Path)
    ap.add_argument("--source", required=True, action="append", type=Path)
    ap.add_argument("--build", required=True, type=Path)
    ap.add_argument("--corner", choices=("tt", "ss", "ff"), default="tt")
    args = ap.parse_args()
    dest = args.build / "pdk"
    data, inputs = create(args.lod, args.source, args.corner)
    dest.mkdir(parents=True, exist_ok=True)
    target = dest / ("models_" + args.corner + ".sp")
    manifest = target.with_suffix(".json")
    if target.exists() or manifest.exists():
        raise FileExistsError("Use a fresh build workspace or an unprepared corner")
    target.write_text(data, encoding="utf8")
    report = dict(
        corner=args.corner,
        inputs=inputs,
        local_mismatch=False,
        model_cards=len(re.findall(r"^\.model\s", data, re.M)),
        sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
    )
    manifest.write_text(json.dumps(report, indent=2) + "\n")
    print(report["model_cards"], "model cards. Local experiment only.")


if __name__ == "__main__":
    main()
