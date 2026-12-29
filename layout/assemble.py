import math

from azlayout import HIO, ios
from coregen import WLW, make
from geo import G, drc, pex
from matrix import PITCH
from mux import mux
from network import verify


def structure(d):
    return 2 * (4 if d <= 4 else 8) + 2 * d


def prepare(d, tag=True, name=None, reg=False, packed=False, short=False, single=False):
    nr = 3 * d + 1 if single else 4 * d if packed else structure(d)
    c = G(name or "mx" + str(d))
    y0 = 3.74 if short else 4.42
    w, h = make(c, nr, y=y0, tag=tag)
    mux(c, nr, y0=y0 + h)
    y2 = y0 + h + 5.44
    ios(c, 8, x0=WLW, y0=y2, join=True, tag=tag)
    c.at(0, y2)
    for j, n in enumerate(["ref", "tr", "az", "off", "azb"]):
        if j == 0 and reg:
            continue
        c.b("m3", 0.06, j * 0.68 - 0.17, WLW + 0.23, j * 0.68 + 0.17)
        c.port("m3", 0.06, j * 0.68 - 0.17, 1.16, j * 0.68 + 0.17, n)
    c.at(0, 0)
    # power pins contact the externally supplied met4 straps at the left edge of the macro
    for yy, n in [(y0 - 1.36, "VGND"), (y0 - 0.68, "VPWR")]:
        c.port("m3", 0.12, yy - 0.17, w - 0.12, yy + 0.17, n, "INOUT", False)
    ht = math.ceil((y2 + HIO + 0.22) / 2.72) * 2.72
    for j in range(8):
        for dx, n in [(1.61, "dn"), (2.07, "dp"), (8.05, "q")]:
            x = WLW + j * PITCH + dx
            c.b("m2", x - 0.14, y2 + HIO - 0.58, x + 0.14, ht - 0.10)
            c.ports[n + str(j)]["shapes"] = [
                [
                    "m2",
                    round(x - 0.14, 4),
                    round(ht - 1.46, 4),
                    round(x + 0.14, 4),
                    round(ht - 0.10, 4),
                ]
            ]
    if reg:
        from bias import integrate

        integrate(c, d, y0 + h, y2, ht)
    c.save(w, ht, True)
    return c


def check(c):
    e = drc(c.name)
    pex(c.name)
    verify(c.name)
    return len(e)
