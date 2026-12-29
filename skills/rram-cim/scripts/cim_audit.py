#!/usr/bin/env python3
"""Small independent checks for RRAM capacity, power accounting and rewrites."""

import argparse
import csv
import json
import math
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def finite(x, name="number"):
    value = float(x)
    require(math.isfinite(value), f"Non-finite {name}")
    return value


def sizing(symbols, features, cells, replicas=2, bits=1, single=False):
    sizes = (symbols, features, cells, replicas, bits)
    require(all(isinstance(n, int) and n > 0 for n in sizes), "Sizes must be positive integers")
    params = 4 * symbols * features
    if single:
        require(
            symbols == 32 and features in (6, 7, 8) and replicas == 2 and bits == 1,
            "Use the 32-symbol, 6/7/8-feature, single-bit reference format",
        )
    used = 3 * params // 2 + 64 if single else params * bits * replicas
    return dict(
        application_weights=params,
        matrix_weights=params // 2,
        input_table_devices=params // 2 if single else used // 2,
        reference_devices=64 if single else 0,
        stored_image_bytes=(params * bits + 7) // 8,
        devices_in_image=used,
        device_budget=cells,
        unallocated_or_shortfall=cells - used,
        raw_storage_fits=used <= cells,
        routed_fit="unknown",
    )


def energy(samples, lo, hi, current_sign="source"):
    """Trapezoidal integration of endpoint powers with clipped operation boundaries.

    Each row contains t_ns, v_V, i_mA. Integrate one independent supply at a time.
    """
    require(current_sign in {"source", "draw"}, "Unknown current direction")
    sign = -1 if current_sign == "source" else 1
    lo, hi = finite(lo), finite(hi)
    require(hi > lo, "Empty or reversed interval")
    power = []
    for row in samples:
        t = finite(row["t_ns"], "time")
        p = sign * finite(row["v_V"], "voltage") * finite(row["i_mA"], "current")
        require(math.isfinite(p), "Non-finite power")
        require(not power or t > power[-1][0], "Time must increase strictly")
        power.append((t, p))
    require(len(power) >= 2 and power[0][0] <= lo < hi <= power[-1][0], "Incomplete trace")
    values = []
    for (t0, p0), (t1, p1) in zip(power, power[1:]):
        a, b = max(t0, lo), min(t1, hi)
        if b <= a:
            continue
        slope = (p1 - p0) / (t1 - t0)
        pa = p0 + (a - t0) * slope
        pb = p0 + (b - t0) * slope
        values.append((b - a) * (pa + pb) / 2)
    e = math.fsum(values)
    return {"elapsed_ns": hi - lo, "energy_pJ": e, "avg_mW": e / (hi - lo)}


def transitions(samples, margin=0.1, disturb=0.02, expected_cells=None):
    """Audit sparse checkpoints without mistaking them for continuous traces.

    CSV samples use step,cell,target,x. target is 0/1 when addressed, blank otherwise.
    Every step includes all cells. Step 0 is a baseline, then one snapshot per write.
    """
    margin, disturb = finite(margin), finite(disturb)
    require(0 <= margin < 0.5 and 0 <= disturb < 0.5, "Invalid limits")
    events = {}
    for r in samples:
        step = int(r["step"])
        cell = r["cell"].strip()
        require(step >= 0 and cell, "Invalid step or cell")
        x = finite(r["x"], "state")
        require(-1e-6 <= x <= 1 + 1e-6, "State outside [0,1]")
        target = r["target"].strip()
        require(target in {"", "0", "1"}, "Expected blank, 0 or 1 target")
        row = events.setdefault(step, {})
        require(cell not in row, "Duplicate device in one snapshot")
        row[cell] = (x, None if not target else int(target))
    require(len(events) >= 2 and sorted(events) == list(range(len(events))), "Missing checkpoint")
    baseline = events[0]
    require(all(v is None for x, v in baseline.values()), "Step 0 must be an initial state")
    if expected_cells is not None:
        require(len(baseline) == expected_cells, "Device count disagrees with map")
    start = {cell: x for cell, (x, _) in baseline.items()}
    last_addressed = dict(start)
    previous = dict(start)
    targeted, neighbours, target_errors, moved, flipped = 0, 0, 0, 0, 0
    max_delta = 0.0
    history = {k: [] for k in start}
    for step in range(1, len(events)):
        now = events[step]
        require(now.keys() == baseline.keys(), "Changed device set")
        require(any(target is not None for _, target in now.values()), "Unmarked write")
        for k, (x, target) in now.items():
            if target is None:
                neighbours += 1
                drift = abs(x - last_addressed[k])
                max_delta = max(max_delta, drift)
                moved += int(drift > disturb)
                flipped += int((x >= 0.5) != (previous[k] >= 0.5))
            else:
                targeted += 1
                bad = abs(x - target) > margin
                target_errors += int(bad)
                last_addressed[k] = x
                if not bad:
                    history[k].append(target)
            previous[k] = x

    def reversed_twice(k):
        if min(abs(start[k]), abs(start[k] - 1)) > margin:
            return False
        vals = [int(start[k] >= 0.5)] + history[k]
        return sum(a != b for a, b in zip(vals, vals[1:])) >= 2

    rewritten = sum(reversed_twice(k) for k in history)
    return dict(
        snapshots=len(events),
        cells=len(start),
        target_samples=targeted,
        neighbour_samples=neighbours,
        target_errors=target_errors,
        neighbour_flips=flipped,
        neighbour_drift_failures=moved,
        max_unaddressed_state_shift=max_delta,
        devices_with_round_trip=rewritten,
        passed=(target_errors == moved == flipped == 0 and rewritten > 0 and neighbours > 0),
        scope="checkpoint values only",
    )


def mixed_map(rows):
    """Recompute the single-ended address mapping without trusting the generator."""
    d, rem = divmod(len(rows) - 64, 192)
    require(rem == 0 and d in (6, 7, 8), "Incorrect total number of array devices")
    seen = set()
    contacts = set()
    names = set()
    for t in rows:
        r, c, b = (int(t[k]) for k in ("row", "column", "side"))
        require(0 <= r < 3 * d + 1 and 0 <= c < 32 and b in (0, 1), "Invalid device index")
        require((r, c, b) not in seen, "Duplicate physical location")
        seen.add((r, c, b))
        if r < d:
            expected, row = "input", 2 * r + b
        elif r == d:
            expected, row = "reference", 4 * d
        else:
            expected, row = "projection", r + d - 1
        require(
            t["role"] == expected
            and int(t["address"]) == row * 4 + c % 4
            and int(t["bit"]) == c // 4,
            "Inconsistent application address",
        )
        require(int(t["physical_group"]) == 4 * r + c % 4, "Incorrect group")
        if "plate" in t:
            require(t["plate"] == f"am_sl{2 * r + b}", "Incorrect source plate")
        element = t["element"]
        require(
            element.removeprefix("am_") == f"r{r}_{c}_{b}" and element not in names,
            "Invalid electrode name",
        )
        names.add(element)
        xy = finite(t["x_um"]), finite(t["y_um"])
        require(xy not in contacts, "Duplicate contact")
        contacts.add(xy)
    return dict(
        addressed_bits=128 * d,
        devices=len(seen),
        contacts=len(contacts),
        reference_devices=64,
        input_devices=64 * d,
        projection_devices=128 * d,
    )


def mapping(rows):
    rows = list(rows)
    if any("role" in row for row in rows):
        return mixed_map(rows)
    identities, contacts, bits = set(), set(), {}
    for row in rows:
        bit = int(row["address"]), int(row["bit"])
        side, key = int(row["side"]), row["element"].strip()
        require(0 <= bit[1] < 8 and bit[0] >= 0 and side in (0, 1), "Invalid address/side")
        require(key and key not in identities, "Duplicate or missing device name")
        xy = finite(row["x_um"]), finite(row["y_um"])
        require(xy not in contacts, "Duplicate contact")
        identities.add(key)
        contacts.add(xy)
        group = bits.setdefault(bit, set())
        require(side not in group, "Duplicate logical polarity")
        group.add(side)
    require(bits and all(g == {0, 1} for g in bits.values()), "Incomplete pair")
    return dict(addressed_bits=len(bits), devices=len(identities), contacts=len(contacts))


def demo():
    samples = [dict(t_ns=t, v_V=1.8, i_mA=i) for t, i in [(0, 0), (10, -1), (20, 0), (25, 0)]]
    events = [
        dict(step=i, cell=str(k), target=str(x) if k < 2 and i else "", x=float(x))
        for i, bits in enumerate([(1, 0, 1, 0), (0, 1, 1, 0), (1, 0, 1, 0)])
        for k, x in enumerate(bits)
    ]
    return dict(
        source="synthetic",
        sizing=sizing(32, 4, 1024),
        power=energy(samples, 0, 20),
        rewrite=transitions(events, expected_cells=4),
    )


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    cli = argparse.ArgumentParser(
        description=__doc__, epilog="Use COMMAND --help for input columns."
    )
    sub = cli.add_subparsers(dest="mode", required=True)
    sub.add_parser("demo", help="Run a synthetic energy and rewrite sanity check")
    p = sub.add_parser(
        "capacity", help="4-table model sizing, before peripheral and routing checks"
    )
    for key in ("symbols", "features", "cells"):
        p.add_argument("--" + key, type=int, required=True)
    p.add_argument(
        "--single-ended",
        action="store_true",
        help="One input device per bit, two per projection weight plus 64 reference devices",
    )
    p.add_argument("--replicas", type=int, default=2)
    p.add_argument("--bits", type=int, default=1)
    p = sub.add_parser("energy", description="CSV columns: t_ns,v_V,i_mA. One supply per file.")
    p.add_argument("csv", type=Path)
    p.add_argument("--from-ns", type=float, required=True)
    p.add_argument("--to-ns", type=float, required=True)
    p.add_argument(
        "--current-sign",
        choices=("draw", "source"),
        default="source",
        help="source = current into a voltage source. draw = positive power drawn.",
    )
    p = sub.add_parser(
        "rewrite", description="CSV: step,cell,target,x. Baseline 0, blank target for bystanders."
    )
    p.add_argument("csv", type=Path)
    p.add_argument("--cells", required=True, type=int)
    p.add_argument("--margin", type=float, default=0.1)
    p.add_argument("--disturb", type=float, default=0.02)
    p = sub.add_parser(
        "map", description="CSV: element,address,bit,side,x_um,y_um. One row for each device."
    )
    p.add_argument("csv", type=Path)
    arg = cli.parse_args()
    try:
        if arg.mode == "demo":
            out = demo()
        elif arg.mode == "capacity":
            out = sizing(
                arg.symbols, arg.features, arg.cells, arg.replicas, arg.bits, arg.single_ended
            )
        elif arg.mode == "energy":
            out = energy(read_csv(arg.csv), arg.from_ns, arg.to_ns, arg.current_sign)
        elif arg.mode == "map":
            out = mapping(read_csv(arg.csv))
        else:
            out = transitions(read_csv(arg.csv), arg.margin, arg.disturb, arg.cells)
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as exc:
        cli.error(str(exc))
    print(json.dumps(out, indent=2, allow_nan=False))
    if out.get("passed") is False or out.get("raw_storage_fits") is False:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
