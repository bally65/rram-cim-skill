"""Self-powered voltage reference, feedback supply, bypass and resistive threshold DAC.
All divider nodes, current paths, and calibration code taps are physically drawn."""

import numpy as np
from coregen import AW, WLW, v12
from primitives import polyres


def left(c, y0):
    c.at(0, y0)
    # 6 matched ~1k units. Targ = approximately AVDD/6. Top device gates supply.
    pts = [0.92 + 0.92 * i for i in range(6)]
    for j, x in enumerate(pts):
        polyres(c, x, 4.20, 7.2, 0.35)
        if j:
            y = 0.43 if j % 2 else 7.97
            c.wire("m1", pts[j - 1], y, x, y, 0.26)
            c.tag("m1", x, y, "targ" if j == 5 else "div" + str(j))
    c.tag("m1", pts[0], 7.97, "supply")
    c.v(1, 0.92, 7.97)
    c.wire("m2", 0.92, 7.97, 0.92, 9.32)
    c.v(1, pts[5], 7.97)
    c.wire("m2", pts[5], 7.97, pts[5], 10.2)
    c.v(2, pts[5], 10.2)
    c.wire("m1", pts[5], 0.43, 6.5, 0.43, 0.26)
    v12(c, 6.5, 0.43, 12.92)
    c.b("m3", 6.16, 12.92 - 0.17, WLW + AW + 12.1, 12.92 + 0.17)
    # PMOS header 6x1.0. Even contacts low, odd high in the layout.
    c.b("nw", 0.10, 8.42, 6.37, 10.83)
    c.b("nw", 5.86, 8.42, 7.05, 9.70)
    c.diff("p", 0.71, 8.66, 5.21, 9.66)
    for j in range(7):
        x = 0.92 + 0.68 * j
        yy = 9.32 if j % 2 == 0 else 8.86
        c.co(x, yy)
        if j == 0:
            c.v(1, x, yy)
    c.wire("m1", 0.92, 9.32, 5.0, 9.32, 0.30)
    c.wire("m1", 0.35, 8.86, 4.32, 8.86, 0.28)
    c.tie(5.995, 9.16, "n")
    c.v(1, 0.35, 8.86)
    c.wire("m2", 0.35, 8.86, 0.35, 13.6)
    c.v(2, 0.35, 13.6)
    c.v(1, 5.995, 9.16)
    c.wire("m2", 5.995, 9.16, 5.995, 13.6)
    c.v(2, 5.995, 13.6)
    for j in range(6):
        x = 1.26 + 0.68 * j
        c.b("po", x - 0.075, 8.50, x + 0.075, 10.07)
        c.pg(x, 10.07)
        c.dev("header" + str(j), "supply", "off", "VPWR", "p", 1.0)
    c.b("npc", 1.0, 9.81, 4.92, 10.33)
    c.wire("m1", 1.26, 10.07, 4.66, 10.07, 0.28)
    v12(c, 2.62, 10.07, 7.48)
    c.b("m3", 0.23, 13.6 - 0.17, WLW + 0.27, 13.6 + 0.17)
    c.b("m3", 0.23, 10.2 - 0.17, WLW + 0.27, 10.2 + 0.17)
    c.tie(1.96, 12.12, "p")
    v12(c, 1.96, 12.12, 10.2)


SHORT_RAILS = False


def reg(c, y0, inset=False, dense=False):
    c.at(WLW + AW, y0)
    # Ground and power from vertical source-line-driver straps.
    for x, yy in [(0.175, 10.20), (0.635, 9.52)]:
        c.b("m2", x - 0.14, -0.45, x + 0.14, yy + 0.19)
    # VRD is carried on two vertical metal2 straps over the source line drivers.
    for x in [1.79, 11.45]:
        c.b("m2", x - 0.14, -0.40, x + 0.14, 0.215)
        c.v(2, x, 0)
    c.b("m3", 1.59, -0.18, 18.25 if SHORT_RAILS else 18.99, 0.18)
    c.b("m3", 0.40, 0.68 - 0.17, 17.74 if inset else 18.68, 0.68 + 0.17)
    c.v(2, 0.635, 0.68)
    c.b("m3", 0.025, 1.36 - 0.17, 16.15 if inset else 18.71, 1.36 + 0.17)
    c.v(2, 0.175, 1.36)
    c.b("m3", -0.25, 10.2 - 0.19, 18.00 if SHORT_RAILS else 19.05, 10.2 + 0.19)
    c.v(2, 0.175, 10.2)
    c.b("m3", -0.25, 7.48 - 0.17, 18.00 if SHORT_RAILS else 18.92, 7.48 + 0.17)
    # n-type series follower, 10 fingers
    X = lambda i: 1.79 + 0.64 * i
    c.diff("n", X(0) - 0.21, 0.35, X(10) + 0.21, 1.55)
    for j in range(11):
        c.co(X(j), 0.62 if j % 2 == 0 else 1.24)
    c.wire("m1", X(0), 0.62, X(10), 0.62, 0.32)
    c.v(1, 1.79, 0.62)
    c.wire("m2", 1.79, 0, 1.79, 0.62)
    c.wire("m1", X(1), 1.24, X(9), 1.24, 0.32)
    v12(c, X(1), 1.24, 0.68)
    for j in range(10):
        x = X(j + 0.5)
        c.b("po", x - 0.075, 0.195, x + 0.075, 1.97)
        c.pg(x, 1.97)
        c.dev(f"pass{j}", "vrd", "bias", "VPWR", "n", 1.20)
    c.b("npc", X(0), 1.71, X(10), 2.23)
    c.wire("m1", X(0.5), 1.97, X(9.5), 1.97, 0.28)
    v12(c, X(8.5), 1.97, 2.04)
    # PMOS differential input pair, nMOS current mirror and tail
    c.b("nw", 9.55, 2.60, 19.25, 6.62)
    c.diff("n", 10.69, 0.35, 13.51, 1.55)
    c.diff("p", 10.69, 3.05, 13.51, 5.45)
    for j in range(3):
        x = 10.90 + 1.20 * j
        for yy in [0.96, 4.12]:
            c.co(x, yy)
            c.v(1, x, yy)
        if j != 1:
            c.wire("m2", x, 0.96, x, 4.12)
        else:
            c.wire("m2", 12.10, 0.96, 12.10, 1.36)
            c.v(2, 12.10, 1.36)
            c.wire("m2", 12.10, 4.12, 12.10, 3.40)
            c.v(2, 12.10, 3.40)
    for j in [0, 1]:
        x = 11.50 + 1.20 * j
        for k in [0, 1]:
            a, b = (0.195, 1.97) if k == 0 else (2.89, 5.88)
            c.b("po", x - 0.175, a, x + 0.175, b)
            c.pg(x, b, 0.39)
        c.dev("mirror" + str(j), "bias" if j else "left", "left", "VGND", "n", 1.2, 0.35)
        c.dev(
            "pair" + str(j), "bias" if j else "left", "vrd" if j else "targ", "tail", "p", 2.4, 0.35
        )
    c.wire("m1", 10.9, 1.97, 12.70, 1.97, 0.28)
    c.v(1, 10.9, 1.97)
    c.tag("m2", 10.9, 3.15, "left")
    c.tag("m2", 13.3, 3.15, "bias")
    if dense:
        c.v(1, 11.50, 5.88)
        c.wire("m2", 11.50, 5.88, 12.08, 5.88)
        c.wire("m2", 12.08, 5.88, 12.08, 12.92)
        c.v(2, 12.08, 12.92)
    else:
        v12(c, 11.50, 5.88, 12.92)
    v12(c, 12.70, 5.88, 6.12)
    # Tail and shutdown transistors.
    c.diff("p", 15.03, 3.35, 16.95, 4.61)
    for x in [15.24, 16.74]:
        c.co(x, 3.98)
    c.b("po", 15.665, 3.19, 16.315, 5.06)
    c.pg(15.99, 5.06, 0.65)
    v12(c, 15.99, 5.06, 7.48)
    v12(c, 15.24, 3.98, 3.40)
    v12(c, 16.74, 3.98, 0.68)
    c.wire("m3", 12.10, 3.40, 15.24, 3.40, 0.36)
    c.tag("m3", 13.45, 3.40, "tail")
    c.dev("tailp", "tail", "off", "VPWR", "p", 1.26, 0.65)
    c.diff("n", 14.65, 0.68, 15.99, 1.16)
    for x in [14.86, 15.78]:
        c.co(x, 0.92)
    c.b("po", 15.245, 0.52, 15.395, 1.97)
    c.pg(15.32, 1.97)
    v12(c, 14.86, 0.92, 2.04)
    v12(c, 15.78, 0.92, 1.36)
    c.wire("m1", 14.27, 1.97, 15.32, 1.97, 0.26)
    v12(c, 14.27, 1.97, 7.48)
    c.dev("rstop", "bias", "off", "VGND", "n", 0.48)
    c.wire("m3", X(8.5), 2.04, 14.86, 2.04, 0.36)
    c.v(2, 13.30, 2.04)
    for x, y, yp, k in [(9.28, 0.87, 1.36, "p"), (17.45, 3.92, 0.68, "n"), (18.37, 0.9, 1.36, "p")]:
        c.tie(x, y, k)
        if inset and x > 18:
            # Route this tap directly to the local VSS source. A long M3 extension
            # would sit inside the pin channel opposite digital signal vias.
            c.wire("m1", 15.78, 0.92, x, 0.92, 0.26)
        else:
            v12(c, x, y, yp)
    # Bypass capacitor on the regulated rail. It uses metal 3 and the special cap plate.
    c.b("m3", 1.83, 2.82, 8.10, 6.87)
    c.b("mim", 2.09, 3.10, 7.27, 6.59)
    c.box("v3", 2.30, 4.76, 0.2, 0.2)
    c.wire("m4", 2.30, 4.76, 2.30, 1.36, 0.40)
    c.v(3, 2.30, 1.36)
    c.v(2, 7.90, 6.12)
    c.wire("m2", 7.90, 6.12, 7.90, 0.0)
    c.v(2, 7.90, 0.0)
    c.b("m3", 8.60, 5.95, 18.25 if SHORT_RAILS else 19.02, 6.29)
    c.v(2, 17.92, 6.12)
    c.v(2, 17.92, 0)
    c.wire("m2", 17.92, 0.0, 17.92, 8.85)
    c.wire("m2", 17.92, 8.85, 18.21, 8.85)
    c.wire("m2", 18.21, 8.85, 18.21, 15.64)
    # Extend BL reference to the common DAC node
    c.b("m3", -0.2, 5.27, 1.37, 5.61)
    c.v(2, 1.15, 5.44)
    c.wire("m2", 1.15, 5.44, 1.15, 8.16)
    c.v(2, 1.15, 8.16)
    c.wire("m3", 1.15, 8.16, 8.97, 8.16, 0.38)


SHIFT = 0.0
BEND = 0.0


def values(d):
    n = 2 * d
    return np.array(
        [0.096 + SHIFT + 0.796 * (i + 0.5) / n + BEND * (1 - 2 * (i + 0.5) / n) for i in range(n)]
    )


def ladder(c, d, y0, ht, levels=None):
    n = 2 * d
    if levels is None:
        levels = values(d)
    f = np.diff(np.r_[0, levels, 1.0])
    assert len(f) == n + 1 and min(f) > 0
    c.at(WLW + AW, y0)
    if n <= 12:
        xs = [1.15 + 1.38 * j for j in range(n + 1)]
    else:
        xs = [1.15] + [2.20 + 2.02 * (j // 2) + 1.24 * (j % 2) for j in range(n)]
    assert xs[-1] < 18.2
    # All resistor bodies have the same width. Only the marked length is counted.
    ls = np.rint(f * 2640.0 * 0.4 / 48.2 * 100.0) / 100.0
    assert max(ls) < 4.85 and min(ls) >= 0.36, ls
    for j, x in enumerate(xs):
        center = 13.12
        polyres(c, x, center, ls[j], 0.40)
        if n > 12 and j and x - xs[j - 1] < 0.9:
            assert ls[j] == ls[j - 1]
            for sg in [-1, 1]:
                cy = center + sg * (ls[j] / 2 + 0.17)
                c.b("npc", xs[j - 1], cy - 0.26, x, cy + 0.26)
        for sign in [-1, 1]:
            yc = center + sign * (ls[j] / 2 + 0.17)
            target = 15.78 if sign == 1 else 10.54
            c.wire("m1", x, yc, x, target, 0.32)
        if j:
            y = 15.78 if j % 2 else 10.54
            c.wire("m1", xs[j - 1], y, x, y, 0.32)
            c.tag("m1", x, y, "tap" + str(j - 1))
            c.v(1, x, y)
            c.wire("m2", x, y, x, 17.14)
        else:
            v12(c, x, 10.54, 10.20)
    # n is even; last top end is VRD.
    path_end = 18.21 if n == 16 else xs[-1] + 0.5
    c.wire("m1", xs[-1], 15.78, path_end, 15.78, 0.30)
    v12(c, path_end, 15.78, 15.64)
    if n not in (12, 16):
        c.wire("m3", xs[-1] + 0.5, 15.64, 18.21, 15.64, 0.38)
        c.v(2, 18.21, 15.64)
    c.box("m3", 18.21, 15.64, 0.70, 0.38)
    if n <= 12:
        for j in range(n):
            sx = xs[j + 1]
            gx = sx + 0.32
            dx = sx + 0.64
            c.diff("n", sx - 0.21, 16.86, dx + 0.21, 18.36)
            c.co(sx, 17.14)
            c.v(1, sx, 17.14)
            c.co(dx, 18.08)
            c.b("po", gx - 0.075, 16.70, gx + 0.075, 18.78)
            c.pg(gx, 18.78)
            px = sx + 0.46
            c.wire("m1", gx, 18.78, px, 18.78, 0.28)
            c.v(1, px, 18.78)
            c.wire("m2", px, 18.78, px, ht - y0 - 0.20)
            c.port("m2", px - 0.14, ht - y0 - 1.24, px + 0.14, ht - y0 - 0.06, "dac" + str(j))
            c.dev(f"tapmos{j}", "ref", "dac" + str(j), "tap" + str(j), "n", 1.50)
        c.b("ns", xs[1], 16.735, xs[-1] + 0.64, 18.485)
        c.wire("m1", 1.61, 18.08, xs[-1] + 0.64, 18.08, 0.30)
    else:
        # Two switches share a common drain, preserving all independent thresholds.
        for j in range(0, n, 2):
            sx, other = xs[j + 1 : j + 3]
            dx = (sx + other) * 0.5
            c.diff("n", sx - 0.21, 16.86, other + 0.21, 18.36)
            c.co(dx, 18.08)
            c.b("npc", sx + 0.31, 18.59, other - 0.31, 18.97)
            for k, source in enumerate((sx, other)):
                tag = j + k
                gx = (source + dx) * 0.5
                c.co(source, 17.14)
                c.v(1, source, 17.14)
                c.b("po", gx - 0.075, 16.70, gx + 0.075, 18.78)
                c.pg(gx, 18.78)
                px = 0.23 + 0.46 * round((gx - 0.23) / 0.46)
                c.v(1, gx, 18.78)
                c.wire("m2", gx, 18.78, gx, 19.25, 0.22)
                if abs(gx - px) > 1e-5:
                    c.wire("m2", gx, 19.25, px, 19.25, 0.22)
                c.wire("m2", px, 19.25, px, ht - y0 - 0.20)
                c.port("m2", px - 0.14, ht - y0 - 1.24, px + 0.14, ht - y0 - 0.06, "dac" + str(tag))
                c.dev("tapmos" + str(tag), "ref", "dac" + str(tag), "tap" + str(tag), "n", 1.50)
        c.b("ns", xs[1], 16.735, xs[-1], 18.485)
        c.wire("m1", 1.61, 18.08, xs[-1] - 0.62, 18.08, 0.30)
    v12(c, 1.61, 18.08, 16.32)
    c.wire("m3", 1.61, 16.32, 8.97, 16.32, 0.38)
    c.v(2, 8.97, 16.32)
    c.wire("m2", 8.97, 8.16, 8.97, 16.32, 0.28)
    c.v(2, 8.97, 8.16)
    c.tie(0.68, 17.18, "p")
    v12(c, 0.68, 17.18, 10.20)


def integrate(c, d, y0, y2, ht):
    for k in ["vrd"]:
        c.ports.pop(k, None)
    left(c, y0)
    reg(c, y0, inset=SHORT_RAILS and d > 4, dense=d > 6)
    ladder(c, d, y0, ht)
