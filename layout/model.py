"""TiOx research assumptions. State voltage is dimensionless; the virtual state capacitor
is isolated and its energy is not added to chip power. No foundry TiOx model is implied."""

import csv
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np

PVT = {
    "tt": ("tt", 1.8, 25),
    "ss": ("ss", 1.6, 100),
    "cold": ("ss", 1.6, -40),
    "ff": ("ff", 1.95, -40),
    "hot": ("ff", 1.95, 100),
}
VOCAB = " abcdefghijklmnopqrstuvwxyz.,?!'"


@dataclass
class Spec:
    corner: str = "tt"
    hi: float = 15.0  # uS at 250 mV
    lo: float = 1.5
    cap: float = 1.0  # fF across each oxide
    vs: float = 1.19  # V, assumed positive threshold
    vr: float = 1.39  # V, assumed magnitude of negative threshold
    ts: float = 80.0  # ns at 0.2 V overdrive
    tr: float = 80.0

    @property
    def v(self):
        return PVT[self.corner][1]


def head(p):
    proc, v, T = PVT[p.corner]
    return f"""* TiOx in-memory inference, conditional low-voltage test
.option scale=1u klu reltol=.0008 vntol=1e-6 abstol=2e-13 method=gear gmin=1e-13
.temp {T}
.include pdk/models_{proc}.sp
Vcore vdd 0 {v}
"""


def fet(n, d, g, s, typ="n", w=0.42, l=0.15):
    model = (
        "sky130_fd_pr__" + typ[0] + "fet_01v8" + dict(n="", p="", nl="_lvt", ph="_hvt")[typ] + "__model"
    )
    bulk = "0" if typ[0] == "n" else "vdd"
    return f"M{n} {d} {g} {s} {bulk} {model} w={w:g} l={l:g} ad={w * 0.29:g} as={w * 0.29:g} pd={2 * (w + 0.29):g} ps={2 * (w + 0.29):g}\n"


def inv(n, a, y, s=1.0):
    return fet(n + "n", y, a, "0", "n", s * 0.65) + fet(n + "p", y, a, "vdd", "p", s * 1.2)


def tg(n, a, b, g, ng, w=1.30):
    return fet(n + "n", a, g, b, "n", w) + fet(n + "p", a, ng, b, "p", w)


def oxide(n, stub, plate, p, start, dynamic=True, fault="", cv=1.0):
    # Positive potential on the bottom electrode is the assumed SET direction.
    v = f"v({stub},{plate})"
    x = f"x_{n}"
    s = f"Cox_{n} {stub} {plate} {p.cap}f\n"
    if dynamic and fault == "":
        s += f".ic v({x})={start:.12g}\nCx_{n} {x} 0 1p\nRguard_{n} {x} 0 1e18\n"
        a = f"min(3,max(0,({v}-{p.vs})*5))"
        b = f"min(3,max(0,(-{v}-{p.vr})*5))"
        s += f"Bx_{n} 0 {x} I={1.0e-3 / p.ts:.10g}*{a}*{a}*(1-v({x}))-{1.0e-3 / p.tr:.10g}*{b}*{b}*v({x})\n"
        st = f"min(1,max(0,v({x})))"
    else:
        st = str({"on": 1, "off": 0}.get(fault, start))
    # Odd cubic at small voltages, capped normalized conductance above 0.25 V.
    q = f"min(1,16*{v}*{v})"
    lo = f"{p.lo * cv * 1e-6:.10g}*(.6923076923+.3076923077*{q})"
    hi = f"{p.hi * cv * 1e-6:.10g}*(.8787878788+.1212121212*{q})"
    if st in ("1", "1.0"):
        expr = hi
    elif st in ("0", "0.0"):
        expr = lo
    else:
        expr = f"({hi}*{st}+{lo}*(1-{st}))"
    s += f"Bmem_{n} {stub} {plate} I={v}*{expr}\n"
    return s


def stepwave(n, wave, risetime=0.15):
    lines = [f"V{n} {n} 0 pwl(0 {wave[0][1]:.10g}"]
    prev = wave[0][1]
    for t, a in wave[1:]:
        if a == prev:
            continue
        lines.append(f"+ {t:.9g}n {prev:.9g} {t + risetime:.9g}n {a:.9g}")
        prev = a
    return "\n".join(lines) + ")\n"


def csvwrite(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def runspice(tag, s, names, stop, maxstep=0.15, prefix="sim", bp=1.0, reuse=False):
    pre = Path(prefix) / tag
    pre.parent.mkdir(exist_ok=True, parents=True)
    if not reuse:
        sig = " ".join(v if v.startswith(("i(", "v(")) else f"v({v})" for v in names)
        s += f""".save {sig}
.control
set wr_singlescale
set numdgt=10
tran {min(maxstep, 0.2)}n {stop:.9g}n 0 {maxstep}n
wrdata {pre}.dat {sig}
quit
.endc
.end
"""
        pre.with_suffix(".sp").write_text(s)
        pre.with_suffix(".json").write_text(json.dumps(dict(names=names, stop=stop, maxstep=maxstep)))
        pre.with_suffix(".dat").unlink(missing_ok=True)
        with pre.with_suffix(".log").open("w") as f:
            subprocess.run(
                ["ngspice", "-b", str(pre.with_suffix(".sp"))], check=True, stdout=f, stderr=f
            )
    a = np.loadtxt(pre.with_suffix(".dat"))
    a[:, 0] *= 1e9
    assert len(a) > 3 and a[-1, 0] > stop - 0.01 and np.all(np.isfinite(a)), pre
    return {"t": a[:, 0], **{name: a[:, j + 1] for j, name in enumerate(names)}}


def en(r, lo, hi, v, src="i(Vcore)"):
    t = r["t"]
    h = np.r_[lo, t[(t > lo) & (t < hi)], hi]
    return -v * 1000 * np.trapezoid(np.interp(h, t, r[src]), h)
