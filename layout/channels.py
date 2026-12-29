"""Characterized by geometry: expose empty pin channels but never metal below a sampling cap."""

import json
import re
from pathlib import Path

import gdstk as gd


def protect(p, access="partial", drive=0, mirror=False):
    """Honor MIM keepouts while opening verified edge channels and adding word drivers."""
    p = Path(p)
    plan = json.loads((p / "plan.json").read_text())
    h = plan["h"]
    w = plan["w"]
    name = plan["macro"]
    info = json.loads(Path("cells/" + name + ".json").read_text())
    if mirror:
        loc = p / "loc.tcl"
        loc.write_text(loc.read_text().replace("orientation R0", "orientation MY"))
        plan["orientation"] = "MY"
    s = (p / "macro.lef").read_text()
    head, o = s.split(" OBS\n")
    macro = gd.read_gds(str(p / "macro.gds")).top_level()[0]

    def add(layer, x, y, u, v):
        nonlocal o
        k = f"  LAYER {layer} ;\n"
        if k not in o:
            raise ValueError(layer)
        o = o.replace(k, k + f"   RECT {x:.3f} {y:.3f} {u:.3f} {v:.3f} ;\n", 1)

    top = (
        max(
            s[4]
            for key, port in info["ports"].items()
            if key not in ("VGND", "VPWR")
            for s in port["shapes"]
            if s[0] == "m3"
        )
        + 0.36
    )
    if not re.search(rf"RECT 0.0 {top:.3f} {w:.3f} {h:.3f} ;", o):
        add("met3", 0, top, w, h)
    if access != "full":
        bot = 3.32 if name.startswith("slim") else 4.0
        ytop = h - (6.2 if name.startswith("slim") else 8.90)
        g1 = macro.get_polygons(layer=68, datatype=20)
        for shape in g1:
            (x, y), (u, v) = shape.bounding_box()
            if not (
                y >= bot + 0.15 - 1e-6 and (v <= ytop - 0.15 + 1.0e-6 or u < 6.20 or x > 76.82)
            ):
                raise ValueError(shape.bounding_box())
        o = re.sub(
            r"(LAYER met1 ;\n)\s*RECT [^;]+;",
            lambda m: (
                m[1]
                + f"   RECT 0 {bot:g} {w:g} {ytop:g} ;\n   RECT 76.25 {ytop:g} {w:g} {h:g} ;\n   RECT 0 {ytop:g} 6.9 {h:g} ;"
            ),
            o,
        )
        if access == "cover":
            add("met1", 0, ytop, w, h)
        extra = 3.7 if name.startswith("slim") else 6.0
        g2 = macro.get_polygons(layer=69, datatype=20)

        def landing(m):
            key, x, y, u, v = m.groups()
            if not key.startswith(("dp", "dn", "q")):
                return m[0]
            if gd.boolean(
                [gd.rectangle((float(x), h - extra), (float(u), float(v)))],
                g2,
                "not",
                precision=0.001,
            ):
                raise ValueError(("cannot extend landing", key))
            return (
                f" PIN {key}\n  DIRECTION "
                + ("OUTPUT" if key.startswith("q") else "INPUT")
                + f" ;\n  USE SIGNAL ;\n  PORT\n   LAYER met2 ;\n   RECT {x} {h - extra:.3f} {u} {v} ;"
            )

        head = re.sub(
            r" PIN (\w+)\n  DIRECTION \w+ ;\n  USE SIGNAL ;\n  PORT\n   LAYER met2 ;\n   RECT ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+) ;",
            landing,
            head,
        )
        o = re.sub(
            r"(LAYER met2 ;\n)\s*RECT [^;]+;",
            lambda m: (
                m[1]
                + f"   RECT 0 0 {w:g} {h - extra - 0.15:.3f} ;\n   RECT 76.55 {h - extra - 0.15:.3f} {w:g} {h - 1.47:.3f} ;"
            ),
            o,
        )
        for lane in range(8):
            xoff = 6.90 + 8.74 * lane
            add("met1", xoff + 2.42, ytop, xoff + 6.78, h)
            add("met2", xoff + 2.52, h - extra - 0.15, xoff + 6.72, h)
    if drive:
        text = (p / "top.sv").read_text()
        ports = []

        def row(m):
            pin, signal = m.groups()
            net = "dst_" + pin
            ports.append(
                f"wire {net};\n(* keep *) sky130_fd_sc_hd__clkinv_{drive} drv_{pin}(.A(~{signal}),.Y({net}));"
            )
            return f".{pin}({net})"

        text = re.sub(r"\.(ga\d+)\(([ab]\[\d+\])\)", row, text)
        if len(ports) != len(info["contacts"]) // 32:
            raise ValueError("row drive mismatch")
        text = text.replace(
            "(* keep *) " + name + " mx (", "\n".join(ports) + "\n(* keep *) " + name + " mx ("
        )
        (p / "top.sv").write_text(text)
        with (p / "black.v").open("a") as f:
            f.write(
                f"(* blackbox *) module sky130_fd_sc_hd__clkinv_{drive}(input A,output Y); endmodule\n"
            )
    (p / "macro.lef").write_text(head + " OBS\n" + o)
    plan.update(access=access, inv_drive=drive)
    (p / "plan.json").write_text(json.dumps(plan, indent=2))


def open_rows(p):
    """Allow third-metal tracks only in gaps between horizontal source rails."""
    p = Path(p)
    info = json.loads((p / "plan.json").read_text())
    assert info["macro"].startswith("slim")
    n = 4 * info["d"]
    w = info["w"]
    h = info["h"]
    y0 = 3.74
    bottom = y0 + 0.68 - 0.18
    top = bottom + 1.36 * (2 * n - 1) + 0.36
    lo, hi = 6.9, 76.48
    m = gd.read_gds(str(p / "macro.gds")).top_level()[0]
    m3 = m.get_polygons(layer=70, datatype=20)
    start, end = 1.4, w - 1.42
    panel = [gd.rectangle((start, 3.31), (end, h))]
    strips = [(start, 3.31, lo, h), (hi, 3.31, end, h), (lo, 3.31, hi, bottom), (lo, top, hi, h)]
    for j in range(n * 2):
        y = y0 + 0.68 + j * 1.36
        strips.append((lo, y - 0.18, hi, y + 0.18))
    protected = [gd.rectangle((x, y), (u, v)) for x, y, u, v in strips]
    gaps = gd.boolean(panel, protected, "not", precision=0.001)
    assert len(gaps) == 2 * n - 1 and not gd.boolean(gaps, m3, "and", precision=0.001)
    # All free gaps must support one 300 nm horizontal stripe on the exact global grid.
    for j in range(n * 2 - 1):
        y = y0 + 1.36 + j * 1.36
        assert abs((y - 0.34) / 0.68 - round((y - 0.34) / 0.68)) < 1.0e-7
        inner = gd.rectangle((lo + 1, y - 0.45), (hi - 1, y + 0.45))
        assert not gd.boolean(inner, m3, "and", precision=0.001)
    lef = p / "macro.lef"
    s = lef.read_text()
    src = f"   RECT 1.4 3.31 {w - 1.42:.3f} {h:.3f} ;"
    assert s.count(src) == 1
    lef.write_text(
        s.replace(
            src, "\n".join(f"   RECT {x:.3f} {y:.3f} {u:.3f} {v:.3f} ;" for x, y, u, v in strips)
        )
    )
    info["m3_rail_gaps"] = len(gaps)
    (p / "plan.json").write_text(json.dumps(info, indent=2))
