"""Flatten geometry for extraction, keep only top-level and analog probe labels.
A separate overlay contains the conceptual TiOx contact footprints on study layer 201/0.
No foundry recognition of layer 201 is assumed."""

import csv
import json
from pathlib import Path

import klayout.db as db


def mark(p):
    p = Path("stage") / p
    meta = json.loads((p / "plan.json").read_text())
    nm = meta["macro"]
    layout = db.Layout()
    layout.read(str(p / "layout.gds"))
    top = layout.top_cell()
    assert top.name == "tt_um_bitlm"
    m = layout.cell(nm)
    assert m
    inst = [i for i in top.each_inst() if i.cell_index == m.cell_index()]
    assert len(inst) == 1
    origin = inst[0].trans
    orientation = meta.get("orientation", "R0")
    if orientation not in ("R0", "MY"):
        raise ValueError(orientation)
    mirror = orientation == "MY"
    assert origin == db.Trans(
        2 if mirror else 0,
        mirror,
        round(1000 * (meta["x"] + (meta["w"] if mirror else 0))),
        round(1000 * meta["y"]),
    ), origin
    info = json.loads(Path(f"cells/{nm}.json").read_text())
    for c in layout.each_cell():
        if c == top:
            continue
        for i in layout.layer_indexes():
            for obj in list(c.shapes(i).each()):
                if not obj.is_text():
                    continue
                if c == m:
                    if obj.text.string not in ["VGND", "VPWR"]:
                        obj.text_string = "am_" + obj.text.string
                else:
                    obj.delete()
    # Name each private lower electrode. These labels are checked against selector terminals.
    for q in info["contacts"]:
        m.shapes(layout.layer(69, 5)).insert(
            db.Text("am_" + q["name"], round(q["x"] * 1000), round(q["y"] * 1000))
        )
    top.flatten(True)
    flat = p / "flat"
    flat.mkdir(exist_ok=True)
    layout.write(str(flat / "base.gds"))
    # Assert no conductive polygon has been edited by the annotation/flatten step.
    base = db.Layout()
    base.read(str(p / "layout.gds"))
    bt = base.top_cell()
    checked = 0
    for i in base.layer_indexes():
        le = base.get_info(i)
        j = layout.layer(le.layer, le.datatype)
        A = db.Region(bt.begin_shapes_rec(i))
        B = db.Region(top.begin_shapes_rec(j))
        if A.count() == 0 and B.count() == 0:
            continue
        delta = A ^ B
        assert delta.count() == 0 and delta.area() == 0, le
        checked += 1
    ox = layout.layer(201, 0)
    rows = []
    for q in info["contacts"]:
        point = origin * db.Point(round(q["x"] * 1000), round(q["y"] * 1000))
        x, y = point.x, point.y
        top.shapes(ox).insert(db.Box(x - 125, y - 125, x + 125, y + 125))
        rows.append(
            dict(
                element="am_" + q["name"],
                row=q["row"],
                column=q["col"],
                side=q["side"],
                address=q["row"] * 4 + q["col"] % 4,
                bit=q["col"] // 4,
                x_um=x / 1000,
                y_um=y / 1000,
                plate="am_sl" + str(2 * q["row"] + q["side"]),
            )
        )
    ins = db.Region(top.begin_shapes_rec(ox))
    assert ins.count() == len(rows) and ins.merged().count() == len(rows)
    for l in [69, 70]:
        metal = db.Region(top.begin_shapes_rec(layout.layer(l, 20)))
        assert (ins.sized(45) - metal).is_empty(), l
    for l in [68, 69, 70]:
        via = db.Region(top.begin_shapes_rec(layout.layer(l, 44)))
        if l == 69:
            assert (ins.sized(60) & via).is_empty()
        # The met1-to-met2 via is intended below the private electrode.
    layout.write(str(p / "research_TiOx.gds"))
    if meta.get("single"):
        from single import mapping

        rows = mapping(rows, meta["d"])
    with (p / "electrodes.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
    print("PASS unchanged drawn layers", checked, "contacts", len(rows), "at", origin, flush=True)
