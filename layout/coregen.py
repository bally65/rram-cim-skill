"""Integral 4T2R core. Two independent WL per pair, complementary local gate drivers.
Regular source line buffers on the right and word receivers on the left."""

from matrix import PITCH, subarray

WLW = 6.9
AW = 8 * PITCH
DP = 9.66
RW = 2 * DP
TOTAL = WLW + AW + RW


def vlead(c, x1, y1, y2, n, tag=True):
    c.b("m2", x1 - 0.14, y1, x1 + 0.14, y2)
    if tag:
        c.tag("m2", x1, y1 + 0.35, n)


def v12(c, x, y, yy):
    c.v(1, x, y)
    c.wire("m2", x, y, x, yy)
    c.v(2, x, yy)


def wlrow(c, i, ports=True, tag=False):
    # local y = j*2.72 + .34. Input pin grid .34 + k*.68
    c.b("nw", 0, 1.36, WLW, 2.72)
    for m, yy in [("ns", 0.68), ("ps", 2.04)]:
        c.b(m, 1.38, yy - 0.335, 3.22, yy + 0.335)
    for j, g, d, s, sg in [(0, 1.38, 1.84, 0.92, -1), (1, 3.22, 2.76, 3.68, 1)]:
        a = f"ga{2 * i + j}"
        q = f"nb{2 * i + j}"
        for k, (typ, y, cy) in enumerate([("n", 0.68, 1.17), ("p", 2.04, 1.55)]):
            c.diff(typ, g - 0.67, y - 0.21, g + 0.67, y + 0.21)
            c.b("po", g - 0.075, y + (0.36 if k else -0.36), g + 0.075, cy)
            c.box("po", g, cy, 0.33, 0.32)
            c.box("npc", g, cy, 0.53, 0.38)
            c.co(g, cy, metal=False)
            c.lm(g, cy, 0.32, 0.24)
            c.v(1, g, cy)
            c.co(d, y)
            c.v(1, d, y)
            c.co(s, y)
            pv = s + sg * 0.46 * k
            c.wire("m1", s, y, pv, y, 0.26)
            c.v(1, pv, y)
            c.dev("wlinv%d_%d_%d" % (i, j, k), q, a, "VPWR" if k else "VGND", typ, 0.42)
        c.box("po", g, 1.36, 0.33, 0.46)
        c.box("m1", g, 1.36, 0.32, 0.46)
        pin_y = 2.04 * j
        out_y = 0.68 + j * 0.68
        c.wire("m2", g, min(pin_y, 1.17), g, max(1.55, pin_y))
        c.v(2, g, pin_y)
        c.wire("m2", d, 0.68, d, 2.04)
        c.v(2, d, out_y)
        end = 4.60 + j * 0.46
        outend = end + 0.92
        for x, yy in [(end, [0.19, 1.17][j]), (outend, [1.55, 2.53][j])]:
            c.b("m1", x - 0.16, yy - 0.10, WLW + 0.25, yy + 0.10)
            c.v(1, x, yy)
            dest = pin_y if x == end else out_y
            c.wire("m2", x, yy, x, dest)
            c.v(2, x, dest)
        c.wire("m3", d, out_y, outend, out_y, 0.34)
        c.wire("m3", 0.23, pin_y, end, pin_y, 0.34)
        if ports:
            c.port("m3", 0.06, pin_y - 0.17, 1.0, pin_y + 0.17, a)
        if tag:
            c.tag("m3", d, out_y, q)


def power(c, lines, h, tag):
    for x, n in lines:
        vlead(c, x, -0.46, h - 0.10, n, False)
        y = -1.36 if n == "VGND" else -0.68
        if n not in ["VGND", "VPWR"]:
            continue
        c.wire("m2", x, -0.24, x, y)
        c.v(2, x, y)
    for y, n in [(-1.36, "VGND"), (-0.68, "VPWR")]:
        c.b("m3", 0.12, y - 0.17, TOTAL - 0.12, y + 0.17)
        if tag:
            c.tag("m3", 0.43, y, n)


def rowdrive(c, i, ports=True, tag=False):
    # M3 SL0,SL1 run along y=.68 and 2.04. M3 drive logic controls at 0 and 1.36.
    c.b("nw", 0, 1.42, RW, 2.70)
    for b in [0, 1]:
        x0 = 1.15 + b * DP
        P = 0.64
        x = lambda j: x0 + j * P
        sl = "sl" + str(2 * i + b)
        zero = "zero"
        rb = "rb"
        c.diff("n", x(0) - 0.21, 0.345, x(10) + 0.21, 1.005)
        for j in range(11):
            yy = 0.47 if j % 2 else 0.875
            c.co(x(j), yy)
        c.wire("m1", x(0), 0.875, x(10), 0.875, 0.26)
        c.wire("m1", x(1), 0.47, x(3), 0.47, 0.26)
        c.wire("m1", x(5), 0.47, x(9), 0.47, 0.26)
        c.v(1, x(1), 0.47)
        c.v(1, x(5), 0.47)
        for j in range(10):
            px = x(j + 0.5)
            c.b("po", px - 0.075, 0.195, px + 0.075, 1.305)
            c.box("po", px, 1.305, 0.33, 0.30)
            c.co(px, 1.305)
            src = "vrd" if j < 4 else "VGND"
            logic = (
                ("en" + str(2 * i + b)) if j < 4 else (("en" + str(2 * i + 1 - b)) if j < 8 else zero)
            )
            c.dev(f"rdn{i}_{b}_{j}", sl, logic, src, "n", 0.66)
        c.b("npc", x(0), 1.11, x(10), 1.50)
        for j, j2 in [(0, 3), (4, 7), (8, 9)]:
            c.wire("m1", x(4.25 if j == 4 else j + 0.5), 1.305, x(j2 + 0.5), 1.305, 0.28)
        for j, e in [(2.5, b), (4.25, 1 - b)]:
            v12(c, x(j), 1.305, e * 1.36)
        c.wire("m1", x(9.5), 1.305, b * DP + 9.25, 1.305, 0.28)
        c.v(1, b * DP + 9.25, 1.305)
        # Six parallel PMOS fingers supply the reset pulse at the top electrode.
        d = lambda j: b * DP + 4.88 + 0.64 * j
        c.diff("p", d(0) - 0.21, 1.83, d(6) + 0.21, 2.25)
        for j in range(7):
            c.co(d(j), 2.04)
            c.v(1, d(j), 2.04)
            if j % 2:
                dest = 0.68 + 1.36 * b
                c.v(1, d(j), 0.875)
                c.wire("m2", d(j), min(0.875, dest), d(j), 2.04)
                c.v(2, d(j), dest)
        for j in range(6):
            g = d(j + 0.5)
            c.b("po", g - 0.075, 1.68, g + 0.075, 2.53)
            c.box("po", g, 2.53, 0.33, 0.32)
            c.co(g, 2.53, metal=False)
            c.lm(g, 2.53, 0.32, 0.24)
            c.dev(f"rdp{i}_{b}_{j}", sl, rb, "VPWR", "p", 0.42)
        c.b("npc", d(0), 2.34, d(6), 2.72)
        c.wire("m1", b * DP + 3.26, 2.53, d(5.5), 2.53, 0.26)
        c.v(1, b * DP + 3.26, 2.53)
        c.b("m1", x(10) - 0.1, 0.745, d(5) + 0.16, 1.005)
        c.b("m3", -0.20, dest - 0.18, d(5) + 0.19, dest + 0.18)
        if tag:
            c.tag("m3", d(5), dest, sl)
        for yy, typ in [(0.68, "p"), (2.04, "n")]:
            tx = x0 - 0.755
            c.tie(tx, yy, typ)
            px = tx + (0.24 if typ == "n" else -0.22)
            c.wire("m1", px, yy, tx, yy, 0.26)
            c.v(1, px, yy)
    for j, yy in [(0, 0.0), (1, 1.36)]:
        c.b("m3", 0.60, yy - 0.17, RW - 0.045, yy + 0.17)
        if ports:
            c.port("m3", RW - 1.0, yy - 0.17, RW - 0.045, yy + 0.17, "en" + str(2 * i + j))


def rowbus(c, h):
    lines = []
    for b in [0, 1]:
        x0 = 1.15 + b * DP
        P = 0.64
        x = lambda j: x0 + j * P
        tx = x0 - 0.755
        lines.extend(
            [
                (x(1), "vrd"),
                (x(5), "VGND"),
                (b * DP + 9.25, "zero"),
                (b * DP + 3.26, "rb"),
                *[(b * DP + 4.88 + 0.64 * j, "VPWR") for j in [0, 2, 4, 6]],
                (tx - 0.22, "VGND"),
                (tx + 0.24, "VPWR"),
            ]
        )
    return lines


def make(c, nr=4, x=0.0, y=2.38, tag=True):
    c.at(x + WLW, y)
    subarray(c, nr, 32, 0, tag=tag)
    for i in range(nr):
        c.at(x, y + i * 2.72)
        wlrow(c, i, True, tag)
        c.at(x + WLW + AW, y + 2.72 * i)
        rowdrive(c, i, True, tag)
    h = nr * 2.72
    c.at(x, y)
    lines = [(0.46, "VPWR"), (0.92, "VGND"), (3.68, "VGND"), (4.14, "VPWR")]
    for j in range(8):
        lines.extend([(WLW + j * PITCH + 0.43, "VGND"), (WLW + j * PITCH + 0.95, "VPWR")])
    for tx, n in rowbus(c, h):
        lines.append((WLW + AW + tx, n))
    power(c, lines, h, True)
    for i, n in enumerate(["vrd", "zero", "rb"]):
        yy = -2.04 - 0.68 * i
        for tx, o in lines:
            if o == n:
                c.wire("m2", tx, -0.25, tx, yy)
                c.v(2, tx, yy)
        c.b("m3", WLW + AW + 0.2, yy - 0.17, TOTAL - 0.045, yy + 0.17)
        c.port("m3", TOTAL - 1.0, yy - 0.17, TOTAL - 0.045, yy + 0.17, n)
    return TOTAL, h
