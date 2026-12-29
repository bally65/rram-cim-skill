from geo import G, drc, pex


def polyres(c, x, y, l, w=0.40):
    # vertical resistor. The identifier excludes the two contacted ends.
    c.box("po", x, y, w, l + 0.68)
    c.box("pres", x, y, w, l)
    for side in [-1, 1]:
        cy = y + side * (l / 2 + 0.17)
        c.co(x, cy)
        c.box("npc", x, cy, w + 0.20, 0.52)


def capacitor(c, x, y, w, h):
    # M3 to upper capacitor plate, with independent via3 connection to M4.
    c.box("m3", x, y, w + 0.48, h + 0.48)
    c.box("mim", x, y, w, h)
    c.box("v3", x, y, 0.20, 0.20)
    c.box("m4", x, y, 0.70, 0.52)


def test():
    c = G("passives")
    polyres(c, 1, 4, 2.0)
    c.tag("m1", 1, 2.83, "rp")
    c.tag("m1", 1, 5.17, "rn")
    capacitor(c, 5, 5, 3.8, 3.8)
    c.tag("m3", 4, 3.2, "bp")
    c.tag("m4", 5, 5, "tp")
    c.tie(3, 0.6, "p")
    c.tag("m1", 3, 0.6, "VGND")
    c.save(8.74, 8.16)
    drc(c.name)
    print(pex(c.name)[:710])
