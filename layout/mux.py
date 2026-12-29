from coregen import AW, WLW, make, v12
from geo import G, drc, pex
from matrix import PITCH, colpos


def mux(c, rows, x0=0.0, y0=0.0):
    # y0 = matrix upper boundary, at 0.34 mod 0.68
    H = 5.44
    c.at(x0 + WLW, y0)
    c.b("nw", 0, 2.80, AW, 5.44)
    for i in range(8):
        c.at(x0 + WLW + i * PITCH, y0)
        X = lambda a: colpos(0) + a * 0.92
        for j in [0, 1]:
            n = 4 * j
            for kind, yy, sig in [("n", 0.94, "sel"), ("p", 4.15, "sez")]:
                w = 0.96
                g_y = 1.80 if kind == "n" else 3.30
                c.diff(kind, X(n) - 0.21, yy - w / 2, X(n + 2) + 0.21, yy + w / 2)
                for k in [n, n + 1, n + 2]:
                    c.co(X(k), yy)
                    c.v(1, X(k), yy)
                for off in [0, 1]:
                    g = X(n + 0.5 + off)
                    port = 2 * j + off
                    wire_y = (port + 4 * (kind == "p")) * 0.68
                    c.b("po", g - 0.075, g_y, g + 0.075, yy + (0.63 if kind == "p" else -0.63))
                    c.pg(g, g_y)
                    v12(c, g, g_y, wire_y)
                    c.dev(
                        "mx%d_%d_%s" % (i, port, kind),
                        "io" + str(i),
                        sig + str(port),
                        "bl" + str(4 * i + port),
                        kind,
                        w,
                    )
            for k in [n, n + 1, n + 2]:
                x = X(k)
                c.wire("m2", x, -0.26 if k % 2 == 0 else 0.94, x, 4.15 if k % 2 == 0 else 5.01, 0.28)
            c.v(1, X(n + 1), 5.01)
        c.wire("m1", X(1), 5.01, X(5), 5.01, 0.30)
        c.tag("m1", X(3), 5.01, f"io{i}")
        for k, y in enumerate([0.94, 4.15]):
            tx = 0.69
            px = 0.95 if k else 0.43
            c.tie(tx, y, "n" if k else "p")
            c.wire("m1", tx, y, px, y, 0.26)
            c.v(1, px, y)
            c.b("m2", px - 0.14, -0.40, px + 0.14, H + 0.08)
    c.at(x0, y0)
    for k in range(8):
        label = ("sez" if k > 3 else "sel") + str(k % 4)
        c.b("m3", 0.06, k * 0.68 - 0.17, WLW + AW - 0.44, k * 0.68 + 0.17)
        c.port("m3", 0.06, k * 0.68 - 0.17, 1.16, k * 0.68 + 0.17, label)
    return H


def make_mux(nr=4, name="tmux"):
    c = G(name)
    w, h = make(c, nr, y=4.42)
    h2 = mux(c, nr, y0=h + 4.42)
    c.save(w, h + 5.44 + h2, True)
    drc(c.name)
    pex(c.name)
    from network import verify

    verify(c.name)
