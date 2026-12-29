"""Map two independent symbol bits into separate legs. Output weights stay paired."""

from pathlib import Path

import gdstk as gd


def mapping(rows, d):
    q = []
    for z in rows:
        r, b, j = int(z["row"]), int(z["side"]), int(z["column"])
        logical = 2 * r + b if r < d else 4 * d if r == d else r + d - 1
        out = dict(z)
        out["physical_group"] = out.pop("address")
        out.update(
            address=logical * 4 + j % 4,
            role="input" if r < d else "reference" if r == d else "projection",
        )
        q.append(out)
    keys = [(r["address"], int(r["bit"])) for r in q]
    assert len(q) == (3 * d + 1) * 64 and set(keys) == {
        (i, j) for i in range(16 * d + 4) for j in range(8)
    }
    return q


def connect(p, d):
    t = p / "top.sv"
    text = t.read_text()
    for i in range(d):
        for b, key in [(0, "1'b0"), (1, "active")]:
            a = f".en{2 * i + b}({key})"
            assert text.count(a) == 1
            text = text.replace(a, f".en{2 * i + b}(x{b}[{2 * d}])")
    if d > 6:
        text = text.replace("wire rb,zero,", "wire e0,e1;\nwire rb,zero,").replace(
            "ctl (.clk", "ctl (.e0(e0),.e1(e1),.clk"
        )
        for b in (0, 1):
            text = text.replace(f"(x{b}[{2 * d}])", f"(e{b})")
        if ".e0(e0)" not in text:
            raise ValueError("Missing bank signals")
    t.write_text(text)


def refine(p):
    p = Path(p)
    f = p / "macro.lef"
    s = f.read_text()
    shape = "RECT 76.140 1.42 96.140 1.92 ;"
    if shape not in s:
        raise ValueError("requires the short macro")
    lib = gd.read_gds(str(p / "macro.gds"))
    m3 = lib.top_level()[0].get_polygons(layer=70, datatype=20)
    edge = gd.rectangle((94.72, 1.42), (96.14, 1.92))
    drawn = gd.boolean(m3, edge, "and")
    revised = gd.rectangle((94.72, 1.52), (96.14, 1.92))
    if not drawn or gd.boolean(drawn, revised, "not", precision=0.001):
        raise ValueError("VRD coverage lost")
    assert min(p.bounding_box()[0][1] for p in drawn) >= 1.53 - 1e-8
    f.write_text(s.replace(shape, "RECT 76.140 1.52 96.140 1.92 ;"))
