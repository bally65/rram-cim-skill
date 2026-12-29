"""Assemble the routed macro, extract its transistor network and check connectivity."""

import os
import sys
from pathlib import Path
import subprocess
from mark import mark
from geo import drc
from compare import check


def main():
    directory = Path(sys.argv[1])
    if directory != Path("stage/shell"):
        raise ValueError("Expected stage/shell inside a generated build directory")
    name = directory.name
    work = Path.cwd()
    text = Path("tech/sky130hd.lyt").read_text()
    text = text.replace("./platforms/sky130hd/", str(work / "tech") + "/")
    inputs = [
        "tech/sky130_fd_sc_hd.tlef",
        "tech/sky130_fd_sc_hd_merged.lef",
        str(directory / "macro.lef"),
    ]
    text = text.replace(
        "<lef-files>merged.lef</lef-files>",
        "".join(f"<lef-files>{work / i}</lef-files>" for i in inputs),
    )
    tech = directory / "tech.lyt"
    tech.write_text(text)
    with (directory / "merge.log").open("w") as f:
        subprocess.run(
            [
                sys.executable,
                "tech/def2stream.py",
                "--design-name",
                "tt_um_bitlm",
                "--in-def",
                str(directory / "tapped.def"),
                "--in-files",
                f"tech/sky130_fd_sc_hd.gds {directory}/macro.gds",
                "--out-file",
                str(directory / "layout.gds"),
                "--tech-file",
                str(tech),
            ],
            check=True,
            stdout=f,
            stderr=f,
        )
    mark(name)
    if drc(name, source=str(directory / "layout.gds"), dest=str(directory / "flat")):
        raise RuntimeError("Full-chip CMOS layout rule violations")
    commands = """drc off
gds readonly true
gds rescale true
gds read base.gds
load tt_um_bitlm
select top cell
expand
extract all
ext2spice lvs
ext2spice cthresh 0.01
ext2spice -o all.pex
quit -noprompt
"""
    flat = directory / "flat"
    (flat / "all.pex").unlink(missing_ok=True)
    with (flat / "extract.log").open("w") as f:
        subprocess.run(
            ["magic", "-dnull", "-noconsole", "-T", os.environ["MAGIC_TECH"]],
            input=commands,
            text=True,
            cwd=flat,
            stdout=f,
            stderr=f,
            check=True,
        )
    check(name)
    print("CMOS routing and graph check complete. No oxide-process signoff.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    main()
