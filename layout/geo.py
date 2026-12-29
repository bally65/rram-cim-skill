"""Parametric physical blocks. All dimensional units in um, on a 5 nm grid."""

import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import gdstk as gd

L = {
    "nw": (64, 20),
    "act": (65, 20),
    "po": (66, 20),
    "ns": (93, 44),
    "ps": (94, 20),
    "licon": (66, 44),
    "li": (67, 20),
    "mcon": (67, 44),
    "m1": (68, 20),
    "v1": (68, 44),
    "m2": (69, 20),
    "v2": (69, 44),
    "m3": (70, 20),
    "v3": (70, 44),
    "m4": (71, 20),
    "mim": (89, 44),
    "npc": (95, 20),
    "sub": (236, 0),
    "pr": (235, 4),
    "tap": (65, 44),
    "lvt": (125, 44),
    "pres": (66, 13),
    "ox": (201, 0),
}
root = Path("cells")


class G:
    def __init__(self, name, x=0, y=0):
        self.name = name
        self.lib = gd.Library(unit=1e-6, precision=1e-9)
        self.c = self.lib.new_cell(name)
        self.x = x
        self.y = y
        self.ports = {}
        self.labels = []
        self.devices = []
        self.contacts = []

    def at(self, x, y):
        self.x = x
        self.y = y

    def b(self, l, x, y, u, v):
        x, u = sorted((self.x + x, self.x + u))
        y, v = sorted((self.y + y, self.y + v))
        g = [x, y, u, v]
        assert all(abs(t * 200 - round(t * 200)) < 1e-5 for t in g) and x != u and y != v, (l, g)
        j, d = L[l]
        self.c.add(gd.rectangle((x, y), (u, v), layer=j, datatype=d))

    def box(self, l, x, y, w, h):
        self.b(l, x - w / 2, y - h / 2, x + w / 2, y + h / 2)

    def wire(self, l, x, y, u, v, w=None):
        assert abs(x - u) < 1.0e-7 or abs(y - v) < 1.0e-7
        if w is None:
            w = {"li": 0.2, "m1": 0.24, "m2": 0.28, "m3": 0.34, "m4": 0.36, "po": 0.15}[l]
        self.b(l, min(x, u) - w / 2, min(y, v) - w / 2, max(x, u) + w / 2, max(y, v) + w / 2)

    def co(self, x, y, dir_="x", metal=True):
        self.box("licon", x, y, 0.17, 0.17)
        self.box("li", x, y, 0.34 if dir_ == "x" else 0.20, 0.20 if dir_ == "x" else 0.34)
        if metal:
            self.lm(x, y)

    def lm(self, x, y, w=0.32, h=0.26):
        self.box("mcon", x, y, 0.17, 0.17)
        self.box("m1", x, y, w, h)

    def v(self, i, x, y):
        if i == 1:
            self.box("v1", x, y, 0.15, 0.15)
            self.box("m1", x, y, 0.32, 0.26)
            self.box("m2", x, y, 0.26, 0.32)
        if i == 2:
            self.box("v2", x, y, 0.20, 0.20)
            self.box("m2", x, y, 0.28, 0.38)
            self.box("m3", x, y, 0.38, 0.38)
        if i == 3:
            self.box("v3", x, y, 0.20, 0.20)
            self.box("m3", x, y, 0.38, 0.38)
            self.box("m4", x, y, 0.38, 0.38)

    def stack(self, x, y, j, k):
        for i in range(j, k):
            self.v(i, x, y)

    def pg(self, x, y, gx=0.33):
        self.box("po", x, y, gx, 0.32)
        self.box("npc", x, y, gx + 0.2, 0.52)
        self.co(x, y)

    def tag(self, l, x, y, n):
        self.c.add(gd.Label(n, (self.x + x, self.y + y), layer=L[l][0], texttype=5))
        self.labels.append([l, round(x + self.x, 4), round(y + self.y, 4), n])

    def port(self, l, x0, y0, x1, y1, name, dir_="INPUT", draw=True):
        if draw:
            self.b(l, x0, y0, x1, y1)
        if name not in self.ports:
            self.tag(l, (x0 + x1) / 2, (y0 + y1) / 2, name)
        self.ports.setdefault(name, dict(direction=dir_, shapes=[]))["shapes"].append(
            [l, *[round(k, 4) for k in (x0 + self.x, y0 + self.y, x1 + self.x, y1 + self.y)]]
        )

    def dev(self, n, d, g, s, k, w, l=0.15):
        self.devices.append([n, d, g, s, "VPWR" if k[0] == "p" else "VGND", k, w, l])

    def diff(self, k, x, y, u, v, s=0.15):
        self.b("act", x, y, u, v)
        self.b("ns" if k[0] == "n" else "ps", x - s, y - 0.125, u + s, v + 0.125)

    def tie(self, x, y, k):
        self.box("tap", x, y, 0.42, 0.44)
        self.box("ns" if k == "n" else "ps", x, y, 0.68, 0.7)
        self.co(x, y)

    def save(self, w, h, ox=False):
        self.at(0, 0)
        for l in ["sub", "pr"]:
            self.b(l, 0, 0, w, h)
        name = self.name
        (root / (name + ".json")).write_text(
            json.dumps(
                dict(
                    w=w,
                    h=h,
                    ports=self.ports,
                    labels=self.labels,
                    devices=self.devices,
                    contacts=self.contacts,
                ),
                indent=1,
            )
        )
        self.lib.write_gds(str(root / (name + ".gds")))
        print(
            "saved",
            name,
            round(w, 4),
            round(h, 4),
            round(w * h, 3),
            "FETs",
            len(self.devices),
            "proposed oxides",
            len(self.contacts),
            flush=True,
        )
        if ox:
            for a in self.contacts:
                self.box("ox", a["x"], a["y"], 0.25, 0.25)
            self.lib.write_gds(str(root / (name + "_ox.gds")))
        return name


def drc(name, source=None, dest=None):
    file = str(root / name) if not dest else dest
    with open(file + ".drc.log", "w") as f:
        subprocess.run(
            [
                sys.executable,
                "tech/klayout_drc.py",
                "--deck",
                "tech/flat.py",
                "--in-gds",
                source or file + ".gds",
                "--report-file",
                file + ".lyrdb",
            ],
            stdout=f,
            stderr=f,
            check=True,
        )
    rr = ET.parse(file + ".lyrdb").getroot().findall("items/item")
    seen = set()
    print("violations", len(rr), Counter(z.findtext("category") for z in rr))
    for z in rr:
        key = z.findtext("category")
        if key not in seen:
            print(key, z.findtext("values/value")[:148])
            seen.add(key)
    return rr


def pex(name):
    subprocess.run(["bash", "extract.sh", name], check=True)
    return Path("cells/" + name + ".pex").read_text()
