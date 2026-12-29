# 8 column groups x 4 columns. Within a group, the analog mux picks one per read.
PITCH = 8.74


def colpos(j):
    return (j // 4) * PITCH + 1.34 + 1.84 * (j % 4) + 0.92


def subarray(c, nr=4, nc=8, start=0, tag=True):
    w = PITCH * (nc // 4)
    h = nr * 2.72
    for i in range(nr):
        y = i * 2.72
        row = i + start
        c.b("nw", 0, y + 1.36, w, y + 2.72)
        for k in range(4):
            yy = y + [0.19, 1.17, 1.55, 2.53][k]
            c.b("m1", 0.04, yy - 0.12, w - 0.04, yy + 0.12)
            if tag:
                c.tag("m1", w - 0.21, yy, ("nb" if k > 1 else "ga") + str(row * 2 + (k % 2)))
        for j in range(2):
            cy = y + 0.68 + j * 1.36
            c.b("m3", 0.04, cy - 0.18, w - 0.04, cy + 0.18)
            if tag:
                c.tag("m3", 0.28, cy, "sl" + str(2 * row + j))
        for j in range(nc):
            x = colpos(j)
            if not i:
                c.b("m2", x - 0.14, 0.015, x + 0.14, h - 0.015)
                if tag:
                    c.tag("m2", x, h - 0.35, "bl" + str(j))
            for k in range(2):
                yc = y + 0.68 + 1.36 * k
                c.b("act", x - 0.75, yc - 0.21, x + 0.75, yc + 0.21)
                c.b("ps" if k else "ns", x - 0.92, yc - 0.335, x + 0.92, yc + 0.335)
                c.co(x, yc)
                c.v(1, x, yc)
                for b in range(2):
                    side = 2 * b - 1
                    g = x + side * 0.29
                    d = x + side * 0.58
                    gy = yc + side * 0.49
                    c.b("po", g - 0.075, yc - side * 0.365, g + 0.075, gy)
                    c.box("po", g, gy, 0.33, 0.32)
                    c.box("npc", x, gy, 1.11, 0.38)
                    c.co(g, gy, metal=False)
                    c.lm(g, gy, 0.32, 0.24)
                    c.co(d, yc)
                    c.v(1, d, yc)
                    if not k:
                        ox_y = yc + b * 1.36
                        c.b("m2", d - 0.19, yc - 0.20, d + 0.19, yc + 1.56)
                        c.contacts.append(
                            dict(
                                name="r%d_%d_%d" % (row, j, b),
                                row=row,
                                col=j,
                                side=b,
                                x=round(d + c.x, 4),
                                y=round(ox_y + c.y, 4),
                            )
                        )
                    c.dev(
                        "Q%d_%d_%d_%d" % (row, j, b, k),
                        f"bl{j}",
                        ("nb" if k else "ga") + str(2 * row + b),
                        f"r{row}_{j}_{b}",
                        "p" if k else "n",
                        0.42,
                    )
        for j in range(nc // 4):
            x = j * PITCH + 0.69
            for k in range(2):
                yc = y + 0.68 + 1.36 * k
                c.tie(x, yc, "n" if k else "p")
                a = x + (0.26 if k else -0.26)
                c.wire("m1", x, yc, a, yc, 0.26)
                c.v(1, a, yc)
                if i == 0:
                    c.b("m2", a - 0.14, 0.015, a + 0.14, h - 0.015)
                    if tag:
                        c.tag("m2", a, h - 0.35, "VPWR" if k else "VGND")
    return w, h
