"""Eight multiplexed bidirectional analog input/output channels.
Each includes the programming current path, auto-zero switch pair, hold capacitor
and inverter gain stages. Local x,y origin sits just above the BL multiplexer."""

from coregen import v12
from matrix import PITCH

HIO = 14.96
GAIN_L = 0.15
MOVE_CONTACT = False


def lane(c, i, join=False, tag=True, top=HIO):
    io = f"io{i}"
    dp = f"dp{i}"
    dn = f"dn{i}"
    ca = f"ca{i}"
    cb = f"cb{i}"
    xx = f"xx{i}"
    i1 = f"ii{i}"
    i2 = f"jj{i}"
    q = f"q{i}"
    gnd = "VGND"
    vcc = "VPWR"
    for x in [0.43, 0.95]:
        c.b("m2", x - 0.14, -0.1 if join else 0.02, x + 0.14, 8.42)
    for k, y in enumerate([0.77, 2.95, 5.28, 7.59]):
        p = 0.95 if k % 2 else 0.43
        c.tie(0.69, y, "n" if k % 2 else "p")
        c.wire("m1", 0.69, y, p, y, 0.26)
        c.v(1, p, y)
    c.b("nw", 0, 2.11, PITCH, 4.32)
    c.b("nw", 0, 6.64, PITCH, 8.72)

    def fet(n, s, a, b, typ, w, l=0.15):
        c.dev(n + str(i), a, s, b, typ, w, l)

    # BL write driver and two low-voltage sampling transistors.
    c.diff("n", 2.05, 0.35, 5.23, 1.19)
    for x in [2.26, 3.18, 4.10, 5.02]:
        c.co(x, 0.77)
    c.wire("m1", 0.43, 0.77, 2.26, 0.77, 0.26)
    c.v(1, 3.18, 0.77)
    c.v(1, 4.10, 0.77)
    v12(c, 5.02, 0.77, 0.0)
    for x, l in [(2.72, 0.20), (3.64, 0.15), (4.56, 0.15)]:
        c.b("po", x - l * 0.5, 0.20, x + l * 0.5, 1.60)
        c.pg(x, 1.60)
    c.wire("m1", 1.61, 1.60, 2.72, 1.60, 0.26)
    c.v(1, 1.61, 1.60)
    c.wire("m2", 1.61, 1.60, 1.61, top - 0.20)
    v12(c, 3.64, 1.60, 0.68)
    v12(c, 4.56, 1.60, 1.36)
    fet("wlo", dn, io, gnd, "n", 0.84, 0.20)
    fet("sm", "tr", io, ca, "n", 0.84)
    fet("ref", "az", ca, "ref", "n", 0.84)
    c.diff("p", 2.05, 2.32, 3.39, 3.58)
    for x in [2.26, 3.18]:
        c.co(x, 2.95)
    c.wire("m1", 0.95, 2.95, 2.26, 2.95, 0.26)
    c.b("po", 2.595, 2.17, 2.845, 3.98)
    c.pg(2.72, 3.98)
    c.wire("m1", 2.07, 3.98, 2.72, 3.98, 0.26)
    c.v(1, 2.07, 3.98)
    c.wire("m2", 2.07, 3.98, 2.07, top - 0.20)
    c.v(1, 3.18, 2.95)
    c.wire("m2", 3.18, -0.43 if join else 0.28, 3.18, 2.95)
    if not join:
        c.tag("m2", 3.18, 0.50, io)
    fet("whi", dp, io, vcc, "p", 1.26, 0.25)
    # Feedback: short the amplifier to its own trip point while Vref is sampled.
    c.b("ns", 5.0, 0.42, 6, 0.99)
    c.diff("n", 5.73, 0.56, 7.99, 0.98)
    c.diff("p", 5.73, 2.53, 7.07, 3.37)
    for x in [5.94, 6.86, 7.78]:
        c.co(x, 0.77)
    for x in [5.94, 6.86]:
        c.co(x, 2.95)
    for x in [5.94, 6.86]:
        for y in [0.77, 2.95]:
            c.v(1, x, y)
        c.wire("m2", x, 0.77, x, 5.28 if x == 5.94 else 4.08)
    c.v(2, 6.86, 4.08)
    c.wire("m3", 6.86, 4.08, 6.40, 4.08, 0.38)
    c.v(2, 6.40, 4.08)
    for x in [6.40, 7.32]:
        c.b("po", x - 0.075, 0.40, x + 0.075, 1.60)
        c.pg(x, 1.60)
        v12(c, x, 1.60, 1.36 if x == 6.40 else 2.04)
    v12(c, 7.78, 0.77, 3.40)
    c.b("po", 6.325, 2.14, 6.475, 3.53)
    c.pg(6.40, 2.14)
    c.box("npc", 6.40, 1.87, 0.53, 0.48)
    v12(c, 6.40, 2.14, 2.72)
    fet("fbn", "az", xx, cb, "n", 0.42)
    fet("fbp", "azb", xx, cb, "p", 0.84)
    fet("pd", "off", cb, gnd, "n", 0.42)
    # Two pairs of CMOS inverters. Adjacent devices share their power diffusion.
    for start in [2.53, 5.94]:
        c.diff("n", start - 0.21, 4.955, start + 2.05, 5.605)
        c.diff("p", start - 0.21, 6.94, start + 2.05, 8.24)
        for dx in [0, 0.92, 1.84]:
            x = start + dx
            for y in [5.28, 7.59]:
                c.co(x, y)
                c.v(1, x, y)
            if dx == 0.92:
                for y, t in [(5.28, 4.76), (7.59, 8.16)]:
                    c.wire("m2", x, y, x, t)
                    c.v(2, x, t)
            else:
                c.wire("m2", x, 5.28, x, 7.59)
        for dx in [0.46, 1.38]:
            x = start + dx
            c.b("po", x - 0.075, 4.80, x + 0.075, 8.40)
            c.pg(x, 6.12)
            c.v(1, x, 6.12)
            if start == 5.94 and dx == 1.38 and GAIN_L > 0.15:
                c.b("po", x - GAIN_L / 2, 4.80, x + GAIN_L / 2, 5.835)
    for j, (a, b) in enumerate([(cb, xx), (xx, i1), (i1, i2), (i2, q)]):
        fet("b%d_n" % j, a, b, gnd, "n", 0.65, GAIN_L if j == 1 else 0.15)
        fet("b%d_p" % j, a, b, vcc, "p", 1.30)
    c.wire("m2", 6.40, 4.08, 6.40, 9.52)
    c.v(2, 5.94, 5.44)
    c.v(2, 7.32, 5.44)
    c.wire("m2", 7.32, 5.44, 7.32, 6.12)
    c.wire("m3", 5.94, 5.44, 7.32, 5.44)
    c.v(2, 7.78, 6.12)
    c.v(2, 2.99, 6.12)
    c.wire("m3", 2.99, 6.12, 7.78, 6.12)
    c.v(2, 2.53, 6.80)
    c.v(2, 3.91, 6.80)
    c.wire("m3", 2.53, 6.80, 3.91, 6.80)
    c.wire("m2", 3.91, 6.12, 3.91, 6.80)
    if MOVE_CONTACT and i == 7:
        # Keep the output line away from the displaced sampling-capacitor return.
        c.v(1, 4.37, 8.76)
        c.wire("m2", 4.37, 7.59, 4.37, 8.76)
        c.wire("m1", 4.37, 8.76, 8.05, 8.76, 0.28)
        c.v(1, 8.05, 8.76)
        c.wire("m2", 8.05, 8.76, 8.05, top - 0.20)
    else:
        c.v(2, 4.37, 8.84)
        c.wire("m2", 4.37, 7.59, 4.37, 8.84)
        c.wire("m3", 4.37, 8.84, 8.05, 8.84)
        c.v(2, 8.05, 8.84)
        c.wire("m2", 8.05, 8.84, 8.05, top - 0.20)
    for y, xx0 in [(3.40, 0.43), (4.76, 0.43), (8.16, 0.95)]:
        c.v(2, xx0, y)
    # Dedicated M3/MIM/M4 area, no M5. Two isolated contacts. C ≈ 30.19 fF.
    c.wire("m2", 4.10, 0.77, 4.10, 4.08)
    c.v(2, 4.10, 4.08)
    c.wire("m3", 4.10, 4.08, 5.02, 4.08)
    c.v(2, 5.02, 4.08)
    c.wire("m2", 5.02, 4.08, 5.02, 10.42)
    c.v(2, 5.02, 10.42)
    c.b("m3", 2.48, 10.15, 6.72, 14.915)
    c.box("mim", 4.60, 12.82, 3.70, 3.70)

    if MOVE_CONTACT and i == 7:
        # Shift the top-plate line away from the same x-track as a 1.6 um supply stripe.
        c.v(2, 6.40, 9.52)
        c.v(3, 3.60, 9.52)
        c.wire("m3", 3.60, 9.52, 6.80, 9.52, 0.36)
        c.box("v3", 3.60, 12.82, 0.2, 0.2)
        c.wire("m4", 3.60, 9.52, 3.60, 12.82, 0.4)
    else:
        c.stack(6.40, 9.52, 2, 4)
        c.wire("m3", 6.40, 9.52, 6.80, 9.52, 0.36)
        c.box("v3", 6.03, 12.82, 0.2, 0.2)
        c.wire("m4", 6.4, 9.52, 6.4, 12.82, 0.4)
        c.wire("m4", 6.4, 12.82, 6.03, 12.82, 0.4)
    for x, n in [(1.61, dn), (2.07, dp), (8.05, q)]:
        c.port("m2", x - 0.14, top - 1.14, x + 0.14, top - 0.06, n, "OUTPUT" if n == q else "INPUT")
    for x, y, name in [
        (4.10, 0.77, ca),
        (6.86, 0.77, cb),
        (5.94, 0.77, xx),
        (7.78, 7.59, i1),
        (2.53, 7.59, i2),
    ]:
        if tag:
            c.tag("m2", x, y, name)


def ios(c, count=8, x0=0.0, y0=0.0, join=False, tag=True):
    for i in range(count):
        c.at(x0 + i * PITCH, y0)
        lane(c, i, join, tag)
    c.at(x0, y0)
    for y, n in [
        (0, "ref"),
        (0.68, "tr"),
        (1.36, "az"),
        (2.04, "off"),
        (2.72, "azb"),
        (3.40, "VGND"),
        (4.76, "VGND"),
        (8.16, "VPWR"),
    ]:
        c.b("m3", 0.04, y - 0.17, count * PITCH - 0.04, y + 0.17)
        if tag:
            c.tag("m3", 0.35, y, n)
