"""Enlarge the first and second legal rows by one vacant site and bias the shared n-well."""

import json
import re
from pathlib import Path


def finish(path):
    p = Path(path)
    plan = json.loads((p / "plan.json").read_text())
    if not plan.get("bias_left"):
        return
    s = (p / "tapped.def").read_text()
    assert plan["x"] == 14.72 and plan["y"] == 2.72 and plan["pad"] == 4
    extra = []
    for r, orientation in [(0, "N"), (1, "FS")]:
        y = 2720 + 2720 * r
        old = f"ROW ROW_{r}_A unithd 2760 {y} {orientation} DO 22 BY 1 STEP 460 0 ;"
        assert s.count(old) == 1
        assert 12880 + 460 <= round(plan["x"] * 1000) - 1380
        # All placed and filler instances end at x=12.88 or lie to the right of this margin.
        pat = rf" - (\S+) sky130_fd_sc_hd__(\w+) .*?PLACED \( (\d+) {y} \)"
        lef = Path("tech/sky130_fd_sc_hd_merged.lef").read_text()
        for name, cell, v in re.findall(pat, s):
            x = int(v)
            if x >= 13340:
                continue
            z = lef.split("MACRO sky130_fd_sc_hd__" + cell + "\n")[1].split(
                "END sky130_fd_sc_hd__" + cell
            )[0]
            w = round(float(re.search(r"SIZE\s+([0-9.]+) BY", z)[1]) * 1000)
            assert x + w <= 12880, (x, w)
        s = s.replace(old, old.replace("DO 22", "DO 23"))
        extra.append(
            f"    - WELL_EDGE_{r} sky130_fd_sc_hd__tapvpwrvgnd_1 + SOURCE DIST + PLACED ( 12880 {y} ) {orientation} ;\n"
        )
    s = s.replace("END COMPONENTS", "".join(extra) + "END COMPONENTS", 1)
    s = re.sub(r"COMPONENTS (\d+) ;", lambda m: "COMPONENTS " + str(int(m[1]) + 2) + " ;", s, 1)
    (p / "tapped.def").write_text(s)
    print("two additional bias taps, one overlapping n-well, 1.38 um margin", flush=True)
