#!/usr/bin/env python3
"""Sweep all comparator boundaries on a local, extracted research macro.

This isolates the memory and sense amplifier. The pins of the macro are driven
directly. Use extracted.py separately to test the controller, power and writes.
"""

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "layout"))
from model import PVT, Spec, csvwrite, head, runspice, stepwave
from network import fetch, subckt


def schedule(d, rows, pattern, seed):
    n = 2 * d
    rng = np.random.default_rng(seed)
    bits = rng.integers(0, 2, (rows, 32), dtype="u1")
    commands = []

    def idle(count=1):
        commands.extend([None] * count)

    def query(t, group, x):
        scores = (bits[-n:, group::4] == x[:, None]).sum(axis=0)
        commands.append((t, group, x, scores, False))
        commands.append((t, group, x, scores, True))

    if pattern == "mixed":
        base = np.arange(n) % 2
        for k in range(32):
            count = k % (n + 1)
            w = 1 - base.copy()
            selected = rng.permutation(n)[:count]
            w[selected] = base[selected]
            bits[-n:, 4 * (k % 8) + k // 8] = w
        idle(2)
        for flip in (0, 1):
            for t in range(1, n + 1):
                g = (t if not flip else n - t + 1) // 8
                query(t, g, base ^ flip)
            idle()
    else:
        words = rng.integers(0, 2, (n, 4), dtype="u1")
        for g in range(4):
            bits[-n:, g::4] = words[:, g, None]
        idle(3)
        for t in range(1, n + 1):
            g = (t - 1) % 4
            for count in (t - 1, t):
                active = 1 - words[:, g].copy()
                pos = rng.permutation(n)[:count]
                active[pos] = words[pos, g]
                query(t, g, active)
            idle()
    return bits, commands, rng


def stimulus(d, rows, cmd):
    on = cmd is not None
    tap, group, feature, _, phase = cmd if on else (d, -1, None, None, False)
    state = dict(
        off=not on, az=on and not phase, azb=not (on and not phase), tr=phase, rb=True, zero=not on
    )
    first = rows - 2 * d
    for j in range(2 * rows):
        i = j // 2
        state["ga" + str(j)] = on and i >= first
        bit = 1 if not on or i < first else int(feature[i - first])
        state["en" + str(j)] = on and j % 2 == bit
    for i in range(2 * d):
        state["dac" + str(i)] = i + 1 == tap
    for i in range(4):
        state["sel" + str(i)] = i == group
        state["sez" + str(i)] = i != group
    for i in range(8):
        state["dp" + str(i)] = True
        state["dn" + str(i)] = False
    return state


def build(spec, d, macro, pattern, seed, per, sigma):
    info, _ = fetch(macro)
    rows = len(info["contacts"]) // 64
    bits, commands, rng = schedule(d, rows, pattern, seed)
    state = [stimulus(d, rows, c) for c in commands]
    cv = (
        {u["name"]: float(np.exp(rng.normal(-(sigma**2) / 2, sigma))) for u in info["contacts"]}
        if sigma
        else None
    )
    src = head(spec) + subckt(macro, spec, bits, cv=cv)
    for pin in state[0]:
        offset = 0.60 if pin == "tr" else 0.0
        src += stepwave(
            pin, [(i * per + offset, int(q[pin]) * spec.v) for i, q in enumerate(state)], 0.25
        )
    for i in range(8):
        src += f"Ctop{i} q{i} 0 18f\n"
    names = (
        ["vrd", "ref"] + [f"q{i}" for i in range(8)] + [f"io{i}" for i in range(8)] + ["i(Vcore)"]
    )
    return commands, src, names


def check(spec, commands, per, wave):
    rows = []
    for i, cmd in enumerate(commands):
        if cmd is None or not cmd[-1]:
            continue
        t, g, _, scores, _ = cmd
        at = (i + 1) * per - 0.45

        def value(key):
            return float(np.interp(at, wave["t"], wave[key]))

        for lane, score in enumerate(scores):
            pin = value("q" + str(lane)) / spec.v
            want = int(score >= t)
            rows.append(
                dict(
                    cycle=i,
                    at_ns=at,
                    threshold=t,
                    group=g,
                    lane=lane,
                    score=int(score),
                    expected=want,
                    observed=int(pin > 0.5),
                    weak=int(0.2 < pin < 0.8),
                    wrong=int((pin > 0.5) != want),
                    read_V=value("vrd"),
                    reference_V=value("ref"),
                    raw_bitline_delta_mV=1000 * (value("io" + str(lane)) - value("ref")),
                )
            )
    return rows


def main(a):
    if not __debug__:
        raise SystemExit("Use Python with assertions enabled")
    os.chdir(a.build.resolve(strict=True))
    if not 2 <= a.period_ns <= 10000 or not 0 <= a.sigma <= 1:
        raise ValueError("Check the clock and spread")
    cfg = json.loads(Path("summary.json").read_text())
    spec = Spec(corner=a.corner)
    seed = a.seed if a.seed is not None else (331 if a.pattern == "mixed" else 128)
    commands, src, names = build(
        spec, cfg["d"], cfg["macro"], a.pattern, seed, a.period_ns, a.sigma
    )
    tag = f"sweep_{a.pattern}_{a.corner}_{seed}_{a.period_ns:g}_{a.sigma:g}".replace(".", "p")
    prefix = Path("sim") / tag
    if prefix.with_suffix(".sp").exists():
        raise FileExistsError("Keep previous waveforms and use a new build")
    if a.deck_only:
        prefix.parent.mkdir(exist_ok=True)
        dest = prefix.with_suffix(".inc")
        if dest.exists():
            raise FileExistsError(dest)
        dest.write_text(src)
        print("Wrote stimuli and extracted devices. No simulation was run.")
        return
    wave = runspice(tag, src, names, len(commands) * a.period_ns, 0.65)
    detail = check(spec, commands, a.period_ns, wave)
    if len(detail) != 32 * cfg["d"]:
        raise ValueError("Incomplete threshold sweep")
    csvwrite(prefix.with_suffix(".csv"), detail)
    errors = sum(x["wrong"] for x in detail)
    weak = sum(x["weak"] for x in detail)
    print(len(detail), "decisions,", errors, "errors,", weak, "low-swing results")
    if errors or weak:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("--pattern", choices=("mixed", "simultaneous"), default="mixed")
    parser.add_argument("--corner", choices=tuple(PVT), default="tt")
    parser.add_argument("--period-ns", type=float, default=20.0)
    parser.add_argument("--seed", type=int)
    parser.add_argument(
        "--sigma",
        type=float,
        default=0.0,
        help="Log standard deviation for independent fixed conductance multipliers",
    )
    parser.add_argument("--deck-only", action="store_true")
    main(parser.parse_args())
