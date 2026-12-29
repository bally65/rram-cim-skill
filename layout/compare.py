"""Full-chip independent graph check. Digital nets come from routed CDL, macro
MOS/passives from the generator's logical netlist. Extracted devices are read
from flattened Magic data. A candidate node map must match the entire edge multiset."""

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np


def cdl(file):
    lib = {}
    for line in (
        re.sub(r"\n\+\s*", " ", Path(file).read_text().lower()).replace("\\", "").splitlines()
    ):
        t = line.split()
        if not t:
            continue
        if t[0] == ".subckt":
            lib[t[1]] = (t[2:], [])
        elif t[0][0] in "mxr":
            lib[next(reversed(lib))][1].append(t)
    return lib


def collect(run):
    p = Path("stage") / run
    meta = json.loads((p / "plan.json").read_text())
    mac = meta["macro"]
    info = json.loads(Path("cells/" + meta.get("cell_variant", mac) + ".json").read_text())
    lib = cdl("tech/sky130hd.cdl")
    lib.update(cdl(p / "macro.cdl"))
    lib.update(cdl(p / "chip.cdl"))
    a = []
    b = []
    ties = []
    short = []
    pins = lib["tt_um_bitlm"][0]
    labels = list(pins)

    def walk(name, nets, scope):
        pt, it = lib[name]
        assert len(pt) == len(nets), (name, len(pt), len(nets))
        mp = dict(zip(pt, nets))

        def x(n):
            return mp.get(n, scope + "/" + n)

        if name == mac.lower():

            def sub(n):
                return mp.get(n.lower(), "am_" + n.lower())

            for _, d, g, s, bulk, k, w, l in info["devices"]:
                a.append(
                    (k + "fet_01v8", round(l * 1000), round(w * 1000), *map(sub, [d, g, s, bulk]))
                )
            chain = ["supply"] + [f"div{i}" for i in range(1, 5)] + ["targ", "VGND"]

            def passive(k, h, w, n, m):
                a.append((k, round(h * 1000), round(w * 1000), sub(n), "vgnd", sub(m), "vgnd"))

            for n, m in zip(chain, chain[1:]):
                passive("poly", 7.2, 0.35, n, m)
            chain = ["VGND"] + ["tap" + str(i) for i in range(2 * meta["d"])] + ["vrd"]
            levels = [
                0.096
                + meta.get("dac_shift", 0)
                + 0.796 * (i + 0.5) / (2 * meta["d"])
                + meta.get("bend", 0.0) * (1 - (i + 0.5) / meta["d"])
                for i in range(2 * meta["d"])
            ]
            for n, m, frac in zip(chain, chain[1:], np.diff(np.r_[0, levels, 1])):
                passive("poly", round(frac * 2640.0 * 0.4 / 48.2, 2), 0.4, n, m)
            passive("mim", 3.49, 5.18, "VGND", "vrd")
            for j in range(8):
                passive("mim", 3.7, 3.7, "cb" + str(j), "ca" + str(j))
            for z in info["contacts"]:
                # Electrode identities are explicit, so a transposed row or bit is rejected.
                labels.append(sub(z["name"]))
            return
        for t in it:
            if t[0][0] == "x":
                walk(t[-1], list(map(x, t[1:-1])), scope + "/" + t[0])
            elif t[0][0] == "m":
                pr = dict(q.split("=") for q in t[6:] if "=" in q)
                a.append(
                    (
                        t[5],
                        round(float(pr["l"]) * 1000),
                        round(float(pr["w"]) * float(pr.get("m", "1")) * 1000),
                        *map(x, t[1:5]),
                    )
                )
            else:
                assert float(t[3]) == 0
                ties.append((x(t[1]), x(t[2])))

    walk("tt_um_bitlm", pins, "")
    for line in (p / "flat/all.pex").read_text().lower().splitlines():
        if not line.startswith("x"):
            continue
        t = line.split()
        pr = dict(v.split("=") for v in t if "=" in v)
        l, w = (round(float(pr[k]) * 1000) for k in ["l", "w"])
        if "res_generic_po" in line or "cap_mim" in line:
            if w == 480 and l == 45:
                short.append(tuple(t[1:3]))
                continue
            b.append(("poly" if "res_generic" in line else "mim", l, w, t[1], "vgnd", t[2], "vgnd"))
        else:
            assert "fet_01v8" in t[5]
            b.append((t[5].split("__")[-1].replace("special_nfet", "nfet"), l, w, *t[1:5]))

    def merge(comp, joints):
        m = {}
        e = defaultdict(int)
        for g, h in joints:
            if h in ("vgnd", "vpwr"):
                g, h = h, g
            assert g in ("vgnd", "vpwr") and h not in m, (g, h)
            m[h] = g
        for k, l, w, d, g, s, u in comp:
            d, g, s, u = (m.get(v, v) for v in (d, g, s, u))
            e[k, l, g, u, *sorted((d, s))] += w
        return [(k, l, w, g, u, d, s) for (k, l, g, u, d, s), w in e.items()], m

    print(
        run,
        "device records",
        len(a),
        len(b),
        "physical",
        Counter(z[0] for z in b),
        "straps",
        len(ties),
        len(short),
        flush=True,
    )
    return merge(a, ties), merge(b, short), labels


def collapse(parts, pins, verbose=False):
    changes = []
    for _ in range(10):
        protect = set(pins)
        edges = defaultdict(list)
        for k, l, w, g, b, d, s in parts:
            protect.update((g, b))
            edges[d].append((k, l, w, g, b, s))
            edges[s].append((k, l, w, g, b, d))
        groups = defaultdict(list)
        for j, rows in edges.items():
            if j in protect or len(rows) < 2:
                continue
            groups[tuple(sorted(rows))].append(j)
        rem = {}
        for key, names in groups.items():
            if len(names) <= 1:
                continue
            for j in names[1:]:
                rem[j] = names[0]
            changes.append([names, key])
        if not rem:
            break
        acc = defaultdict(int)
        for k, l, w, g, b, d, s in parts:
            acc[k, l, g, b, *sorted([rem.get(d, d), rem.get(s, s)])] += w
        parts = [(k, l, w, g, b, d, s) for (k, l, g, b, d, s), w in acc.items()]
    if verbose:
        print(
            "identical internal junctions",
            sum(len(j[0]) - 1 for j in changes),
            len(parts),
            Counter(
                j[0][0].split("/")[1] if "/" in j[0][0] else "anon" for j in changes
            ).most_common(3),
        )
        print("nodes", len({n for a in parts for n in a[3:]}))
    return parts, changes


def check(name):
    (lhs, lm), (rhs, rm), pins = collect(name)
    lhs, a = collapse(lhs, pins)
    rhs, b = collapse(rhs, pins)
    print("Identical folded nodes", len(a), len(b))
    assert Counter(k[:3] for k in lhs) == Counter(k[:3] for k in rhs), (
        (Counter(k[:3] for k in lhs) - Counter(k[:3] for k in rhs)).most_common(5),
        (Counter(k[:3] for k in rhs) - Counter(k[:3] for k in lhs)).most_common(5),
    )
    alias = lambda x, y: x.get(y, y)
    assert all((p in lm) == (p in rm) and alias(lm, p) == alias(rm, p) for p in pins)
    print("Tie cells normalized on both sides:", len(lm), len(rm))

    def graph(components):
        nodes = defaultdict(list)
        for typ, l, w, g, b, x, y in components:
            for k, q, r, s, u in (
                (0, g, b, x, y),
                (1, b, g, x, y),
                (2, x, y, g, b),
                (2, y, x, g, b),
            ):
                nodes[q].append((typ, l, w, k, r, s, u))
        return nodes

    g, h = graph(lhs), graph(rhs)
    print("net count", len(g), len(h))
    assert len(g) == len(h)

    def base(nodes):
        return {a: 1 + pins.index(a) if a in pins else 0 for a in nodes}

    def refine(nodes, lab, idx):
        out = {}
        for n, connections in nodes.items():
            sig = (
                lab[n],
                tuple(
                    sorted(
                        (t, l, w, k, lab[r], *sorted([lab[s], lab[u]]))
                        if k < 2
                        else (t, l, w, k, lab[r], lab[s], lab[u])
                        for t, l, w, k, r, s, u in connections
                    )
                ),
            )
            out[n] = idx.setdefault(sig, len(idx))
        return out

    x = base(g)
    y = base(h)
    for j in range(80):
        idx = {}
        x1 = refine(g, x, idx)
        y1 = refine(h, y, idx)
        if Counter(x1.values()) != Counter(y1.values()):
            mismatch = Counter(x1.values()) - Counter(y1.values())
            print("first mismatch", j, [(a, k) for a, k in x1.items() if k in mismatch][:14])
            raise ValueError()
        if len(idx) == len(set(x.values())):
            break
        x = x1
        y = y1
    print("refinement rounds", j, "classes", len(idx))
    g1 = defaultdict(list)
    h1 = defaultdict(list)
    for n, k in x.items():
        g1[k].append(n)
    for n, k in y.items():
        h1[k].append(n)
    print("unresolved", Counter(len(v) for v in g1.values()))
    mapping = {n: r for k in g1 for n, r in zip(sorted(g1[k]), sorted(h1[k]))}
    for pin in pins:
        assert mapping.get(pin, pin) == pin
    assert len(mapping) == len(set(mapping.values())) == len(g)

    def canon(t):
        k, l, w, u, b, d, s = t
        return k, l, w, mapping[u], mapping[b], *sorted([mapping[d], mapping[s]])

    translated = Counter(canon(t) for t in lhs)
    assert translated == Counter(rhs), list((translated - Counter(rhs)).items())[:15]
    print(
        "PASS complete flat match:",
        len(lhs),
        "normalized circuit elements and",
        len(pins),
        "top ports plus electrode anchors",
    )
    Path("stage/" + name + "/netmap.json").write_text(json.dumps(mapping))
