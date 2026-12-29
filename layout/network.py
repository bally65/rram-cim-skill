"""Strict connectivity check: compare transistor multisets, contacts and passives
against an independent logical-index-to-electrode map. No MOS is dropped."""

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from model import oxide


def flatdev(d, g, s, b, m, w, l):
    return (tuple(sorted((d, s))), g, b, m, round(w, 5), round(l, 5))


def fetch(name):
    info = json.loads(Path("cells/" + name + ".json").read_text())
    lines = Path("cells/" + name + ".pex").read_text().splitlines()
    return info, lines


def maparray(info, lines):
    # Derive location from BL and physical gate, cross-check mapped oxide over diffusion.
    lay = {(q["row"], q["col"], q["side"]): q for q in info["contacts"]}
    seen = defaultdict(list)
    matches = {}
    rev = {}
    for l in lines:
        if not l.startswith("X"):
            continue
        t = l.split()
        if len(t) < 7:
            continue
        k, d, g, s, b, dev = t[:6]
        if not re.fullmatch(r"(ga|nb)\d+", g):
            continue
        if d.startswith("bl") and d[2:].isdigit():
            bl, stub = d, s
        elif s.startswith("bl") and s[2:].isdigit():
            bl, stub = s, d
        else:
            continue
        y = int(g[2:])
        ij = (y // 2, int(bl[2:]), y % 2)
        cell = lay[ij]
        assert (g.startswith("nb") and b == "VPWR") or (g.startswith("ga") and b == "VGND")
        assert stub.startswith("a_") or stub == cell["name"], (stub, cell["name"])
        if stub.startswith("a_"):
            a = stub.replace("#", "").split("_")
            assert abs(int(a[1]) / 200.0 - cell["x"]) < 0.23, (stub, cell)
            assert -0.1 < cell["y"] - int(a[2]) / 200.0 < 1.70, (stub, cell)
        seen[ij].append(g[:2])
        assert stub not in matches or matches[stub] == cell["name"]
        assert cell["name"] not in rev or rev[cell["name"]] == stub
        matches[stub] = cell["name"]
        rev[cell["name"]] = stub
    assert len(matches) == len(lay) and all(sorted(t) == ["ga", "nb"] for t in seen.values()), (
        len(matches),
        len(lay),
    )
    return matches


def verify(name, verbose=True):
    info, lines = fetch(name)
    ren = maparray(info, lines)
    expected = Counter(flatdev(d, g, s, b, m, w, l) for id_, d, g, s, b, m, w, l in info["devices"])
    actual = Counter()
    for l in lines:
        if not l.startswith("X"):
            continue
        t = l.split()
        if len(t) < 7 or "fet_" not in t[5]:
            continue
        d, g, s, b = map(lambda n: ren.get(n, n), t[1:5])
        m = t[5]
        pr = dict(x.split("=") for x in t[6:] if "=" in x)
        kind = {"nfet_01v8": "n", "pfet_01v8": "p", "nfet_01v8_lvt": "nl", "pfet_01v8_hvt": "ph"}[
            m.split("__")[-1]
        ]
        actual[flatdev(d, g, s, b, kind, float(pr["w"]), float(pr["l"]))] += 1
    if expected != actual:
        print("MISSING", (expected - actual).most_common(6))
        print("EXTRA", (actual - expected).most_common(6))
        raise AssertionError(name)
    if verbose:
        print("MATCH", name, sum(actual.values()), "MOS", len(ren), "oxide connections")
    return ren


def netlist(lines, rename, pre="t", rsh=48.2):
    s = []
    for l in lines:
        if not l or l[0] not in "XC":
            continue
        t = l.split()
        tag = pre + "_" + t[0]
        if l[0] == "C":
            s.append(f"C{tag} {rename(t[1])} {rename(t[2])} {t[3]}")
            continue
        if "res_generic_po" in l or "cap_mim_m3" in l:
            i = next(i for i, v in enumerate(t) if v.startswith("sky130_fd_pr__"))
            pr = dict(v.split("=") for v in t[i + 1 :] if "=" in v)
            w, h = float(pr["w"]), float(pr["l"])
            if "res_generic_po" in l:
                q = "R"
                v = f"{rsh * h / w:.9g}"
            else:
                q = "C"
                v = f"{2.0 * w * h + 0.38 * (w + h):.9g}f"
            s.append(f"{q}{tag} {rename(t[1])} {rename(t[2])} {v}")
        else:
            assert "fet_01v8" in l and t[5].startswith("sky130_fd_pr__"), l
            m = t[5].replace("special_nfet", "nfet") + "__model"
            s.append(" ".join(["M" + tag, *[rename(n) for n in t[1:5]], m, *t[6:]]))
    return "\n".join(s) + "\n"


def subckt(name, p, arr=None, dyn=None, cv=None, faults=None):
    info, lines = fetch(name)
    ren = verify(name, False)

    def node(x):
        return {"VPWR": "vdd", "VGND": "0"}.get(x, ren.get(x, x.replace("#", "_n")))

    s = netlist(lines, node)
    if info["contacts"]:
        assert arr is not None
        for q in info["contacts"]:
            r, j, b, k = q["row"], q["col"], q["side"], q["name"]
            st = int(b == arr[r, j]) if arr.ndim == 2 else arr[r, j, b]
            dynamic = dyn == "all" or dyn is not None and (r, j) in dyn
            s += oxide(
                k,
                k,
                "sl" + str(r * 2 + b),
                p,
                st,
                dynamic,
                (faults or {}).get(k, ""),
                (cv or {}).get(k, 1.0),
            )
    return s
