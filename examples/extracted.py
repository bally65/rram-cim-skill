#!/usr/bin/env python3
"""Run an optional pin-level ngspice experiment against a locally extracted shell.

Only the primary inputs, the supply and the initial oxide states are driven.
The query oracle supplies expected samples, never an electrical stimulus inside
the design. The two programming commands and three inferences in live mode share
one transient and one set of oxide state variables.
"""

import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path

import numpy as np
from fixture import create
from queries import demonstration, embedding_change, evaluate

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "layout"))
sys.path.insert(0, str(ROOT / "skills" / "rram-cim" / "scripts"))
from cim_audit import mapping
from completion import find_completion
from model import PVT, Spec, en, head, oxide, runspice, stepwave
from network import netlist


def node(pin):
    return {"VGND": "0", "VPWR": "vdd"}.get(
        pin, re.sub(r"\[(\d+)\]", r"_\1", pin).replace("#", "_n").lower()
    )


class Schedule:
    def __init__(self, d, image, period, tree=False):
        self.tree = tree
        self.d = d
        self.image = bytearray(image)
        self.period = period
        self.time = 0.0
        self.clocks = []
        self.checks = []
        self.actions = []
        self.states = []
        for _ in range(3):
            self.cycle()

    def cycle(self, ui=0, uio=0, width=None):
        duration = self.period if width is None else width
        self.clocks.append((self.time, duration, ui, uio))
        self.time += duration

    def sample(self, bus, value, mask=255):
        at = self.time + self.period / 4 - 0.3 if bus == "am_q" else self.time - 0.2
        self.checks.append(dict(bus=bus, at_ns=at, value=value, mask=mask))

    def infer(self, pair):
        start = self.time
        pred = evaluate(self.image, self.d, pair, tree=self.tree)
        for i, addr in enumerate(pred["reads"]):
            self.cycle(0x40 + pair // 32 if i == 0 else 0, pair % 32 if i == 0 else 0)
            self.cycle()
            self.sample("am_q", self.image[addr])
        for _, _, expected in pred["probes"]:
            self.cycle()
            self.cycle()
            self.sample("am_q", expected)
        self.cycle()
        self.sample("uo_out_", 192 + pred["prediction"])
        self.actions.append(
            dict(
                op="infer",
                start_ns=start,
                stop_ns=self.time,
                cycles=pred["cycles"],
                pair=pair,
                winner=pred["prediction"],
            )
        )
        self.cycle()

    def configure(self):
        self.cycle(8, 0)
        self.sample("uo_out_", 192, 224)
        self.cycle()

    def program(self, addr, value, pulse):
        start = self.time
        for op in range(3):
            self.cycle(128 + addr if not op else 0, value if not op else 0)
            self.cycle()
            self.cycle(width=pulse)
            self.cycle()
        for _ in range(2):
            self.cycle()
            self.cycle()
            self.sample("am_q", value)
        self.cycle()
        self.sample("uo_out_", 192, 224)
        self.actions.append(
            dict(
                op="program",
                start_ns=start,
                stop_ns=self.time,
                address=addr,
                value=value,
                cycles=17,
                pulse_clock_ns=pulse,
            )
        )
        self.image[addr] = value
        self.states.append((self.time - 0.2, bytes(self.image), addr))
        self.cycle()
        start = self.time
        self.cycle(32, addr)
        self.cycle()
        self.sample("am_q", value)
        self.cycle()
        self.sample("uo_out_", value)
        self.actions.append(
            dict(
                op="readback",
                start_ns=start,
                stop_ns=self.time,
                address=addr,
                value=value,
                cycles=3,
            )
        )
        self.cycle()

    def sources(self, spec):
        s = head(spec)
        s += f"Vena ena 0 {spec.v}\n"
        s += stepwave("rst_n", [(0, 0), (3 * self.period - 0.5, spec.v)], 0.2)
        s += "Vmain clk 0 pwl(0 0"
        for t, duration, _, _ in self.clocks:
            rising = t + self.period / 4
            falling = t + duration - self.period / 4
            s += f"\n+ {rising - 0.1:g}n 0 {rising + 0.1:g}n {spec.v} {falling - 0.1:g}n {spec.v} {falling + 0.1:g}n 0"
        s += ")\n"
        for i in range(8):
            for offset, base in [(2, "ui_in_"), (3, "uio_in_")]:
                s += stepwave(
                    base + str(i),
                    [(r[0], ((r[offset] >> i) & 1) * spec.v) for r in self.clocks],
                    0.2,
                )
            for prefix in ("uo_out_", "uio_oe_", "uio_out_"):
                s += f"Cpad{prefix}{i} {prefix}{i} 0 15f\n"
        return s


def state_for(image, terminal):
    if terminal.get("role") == "reference":
        return int(terminal["side"] == "0")
    if terminal.get("role") == "input":
        return (image[int(terminal["address"])] >> int(terminal["bit"])) & 1
    return int(
        ((image[int(terminal["address"])] >> int(terminal["bit"])) & 1) == int(terminal["side"])
    )


def circuit(work, image, spec, dynamic):
    data = (work / "flat" / "all.pex").read_text().splitlines()
    with (work / "electrodes.csv").open(newline="") as f:
        terminals = list(csv.DictReader(f))
    single = json.loads((work / "plan.json").read_text()).get("single", False)
    audit = mapping(terminals)
    if audit["addressed_bits"] != len(image) * 8 or bool(audit.get("reference_devices")) != single:
        raise ValueError("Invalid electrode map")
    if not single:
        ids = {(int(row["address"]), int(row["bit"]), int(row["side"])) for row in terminals}
        expected = {(i, j, b) for i in range(len(image)) for j in range(8) for b in (0, 1)}
        if ids != expected:
            raise ValueError("Invalid image addresses")
    lines = [netlist(data, node, "device")]
    transistors = {}
    for line in data:
        fields = line.split()
        if not line.startswith("X") or "fet_01v8" not in line:
            continue
        for a, b in ((fields[1], fields[3]), (fields[3], fields[1])):
            if a.startswith("am_r") and re.fullmatch(r"am_r\d+_\d+_[01]", a):
                transistors.setdefault(a, []).append((fields[2], b, fields[4]))
    names = set()
    for t in terminals:
        r, c, b = (int(t[k]) for k in ("row", "column", "side"))
        pin = t["element"]
        if (
            pin != f"am_r{r}_{c}_{b}"
            or pin in names
            or t["plate"] != f"am_sl{2 * r + b}"
            or int(t["physical_group" if single else "address"]) != 4 * r + c % 4
            or int(t["bit"]) != c // 4
        ):
            raise ValueError(f"Invalid terminal at {pin}")
        if sorted(transistors.get(pin, [])) != [
            (f"am_ga{2 * r + b}", f"am_bl{c}", "VGND"),
            (f"am_nb{2 * r + b}", f"am_bl{c}", "VPWR"),
        ]:
            raise ValueError(f"Wrong or missing selector for {pin}")
        names.add(pin)
        lines.append(oxide(pin, pin, t["plate"], spec, state_for(image, t), dynamic))
    if names != set(transistors):
        raise ValueError("Unaccounted selector")
    return "".join(lines), terminals


def analyse(plan, spec, wave, terminals, initial):
    times = wave["t"]
    if np.any(np.diff(times) < 0) or abs(times[0]) > 0.001 or times[-1] < plan.time - 0.01:
        raise ValueError("Incomplete operation trace")
    samples = []
    for sample in plan.checks:
        observed = 0
        weak = 0
        for i in range(8):
            x = np.interp(sample["at_ns"], times, wave[sample["bus"] + str(i)]) / spec.v
            if 0.2 < x < 0.8:
                weak |= 1 << i
            if x > 0.5:
                observed |= 1 << i
        ok = not ((weak | (observed ^ sample["value"])) & sample["mask"])
        samples.append(dict(**sample, observed=observed, weak=weak, ok=ok))
    operations = []
    for command in plan.actions:
        a, b = command["start_ns"], command["stop_ns"]
        e = float(en(wave, a, b, spec.v))
        operations.append(dict(**command, energy_pJ=e, avg_mW=e / (b - a)))
    writes = []
    for when, image, addr in plan.states:
        wrong = 0
        peak_target = 0.0
        peak_untouched = 0.0
        for t in terminals:
            x = wave["x_" + t["element"]]
            ref = state_for(initial, t)
            if abs(x[0] - ref) > 1.0e-6:
                raise ValueError("Invalid initial condition")
            mismatch = abs(float(np.interp(when, times, x)) - state_for(image, t))
            wrong += int(mismatch >= 0.5)
            if int(t["address"]) == addr:
                peak_target = max(peak_target, mismatch)
            else:
                peak_untouched = max(peak_untouched, float(np.max(abs(x - ref))))
        selected = sum(int(t["address"]) == addr for t in terminals)
        writes.append(
            dict(
                at_ns=when,
                address=addr,
                wrong_states=wrong,
                selected=selected,
                other=len(terminals) - selected,
                max_target_error=peak_target,
                max_other_shift_over_transient=peak_untouched,
                ok=wrong == 0 and peak_target <= 0.1 and peak_untouched <= 0.02,
            )
        )
    completions = []
    for i, cmd in enumerate(plan.actions):
        if cmd["op"] != "infer":
            continue
        first = cmd["start_ns"]
        stop = plan.actions[i + 1]["start_ns"] if i + 1 < len(plan.actions) else plan.time
        sequence = []
        for t, span, _, _ in plan.clocks:
            if first <= t < stop:
                bus = weak = 0
                for bit in range(8):
                    v = np.interp(t + span - 0.2, times, wave["uo_out_" + str(bit)]) / spec.v
                    if v > 0.5:
                        bus |= 1 << bit
                    if 0.2 < v < 0.8:
                        weak |= 1 << bit
                sequence.append((bus, weak))
        result = find_completion(sequence, cmd["cycles"], cmd["winner"])
        if result["seen"]:
            end = first + plan.period * result["actual_cycle"]
            result["energy_to_flag_pJ"] = float(en(wave, first, end, spec.v))
        completions.append(result)
    return dict(
        samples=samples,
        operations=operations,
        writes=writes,
        completions=completions,
        passed=all(x["ok"] for x in samples + writes + completions),
    )


def main(args):
    if not __debug__:
        raise SystemExit("Run Python with assertions enabled")
    if not (
        2 <= args.period_ns <= 10000
        and args.period_ns <= args.pulse_ns <= 1e6
        and 0 < args.step_ns <= args.period_ns / 4
    ):
        raise ValueError("Invalid period, pulse or integration step")
    os.chdir(args.build.resolve(strict=True))
    work = Path("stage/shell")
    if not (work / "netmap.json").is_file():
        raise FileNotFoundError("Run the integrated flow and verify connectivity first")
    d = json.loads((work / "plan.json").read_text())["d"]
    if not (
        0 < args.lo_us < args.hi_us < 1.0e6
        and 0 < args.cap_ff < 1.0e5
        and 0 < args.set_tau_ns <= 1.0e9
        and 0 < args.reset_tau_ns <= 1.0e9
        and 0 < args.set_v < 10
        and 0 < args.reset_v < 10
    ):
        raise ValueError("Check positive material parameters and conductance ordering")
    spec = Spec(
        corner=args.corner,
        hi=args.hi_us,
        lo=args.lo_us,
        cap=args.cap_ff,
        vs=args.set_v,
        vr=args.reset_v,
        ts=args.set_tau_ns,
        tr=args.reset_tau_ns,
    )
    if not Path("pdk/models_" + PVT[spec.corner][0] + ".sp").is_file():
        raise FileNotFoundError("Supply the local model include documented in docs/TRANSIENT.md")
    image, gold = create(d, args.seed)
    shared = args.mode == "shared"
    if shared and not json.loads((work / "plan.json").read_text()).get("single"):
        raise ValueError("Shared-input test requires a single-ended build")
    demo = embedding_change(image, d) if shared else demonstration(image, d)
    if gold[demo["pair"]] != demo["before"]:
        raise ValueError("Inconsistent synthetic example")
    tree = json.loads((work / "plan.json").read_text()).get("policy") == "tree"
    plan = Schedule(d, image, args.period_ns, tree=tree)
    live = args.mode in ("live", "shared")
    if live:
        plan.configure()
    plan.infer(demo["pair"])
    if live:
        for val in (demo["changed"], demo["original"]):
            plan.program(demo["address"], val, args.pulse_ns)
            if shared:
                peer = demo["neighbour"]
                start = plan.time
                plan.cycle(32, peer)
                plan.cycle()
                plan.sample("am_q", image[peer])
                plan.cycle()
                plan.sample("uo_out_", image[peer])
                plan.actions.append(
                    dict(
                        op="peer",
                        start_ns=start,
                        stop_ns=plan.time,
                        address=peer,
                        cycles=3,
                        value=image[peer],
                    )
                )
                plan.cycle()
            plan.infer(demo["pair"])
    if args.follow:
        if live:
            raise ValueError("Use --follow with an isolated inference")
        # Twelve embedding clocks and at most five levels with four group reads.
        for _ in range(max(0, 54 - plan.actions[0]["cycles"])):
            plan.cycle()
    body, terminals = circuit(work, image, spec, live)
    names = ["clk"] + [p + str(i) for p in ("am_q", "uo_out_") for i in range(8)]
    if live:
        names.extend("x_" + r["element"] for r in terminals)
    names.append("i(Vcore)")
    output = Path("sim")
    output.mkdir(exist_ok=True)
    tag = f"test_{args.mode}_{args.corner}_{args.seed}"
    if args.follow:
        tag += "_follow"
    record = output / (tag + "_result.json")
    if record.exists() or (output / (tag + ".sp")).exists():
        raise FileExistsError("Preserve old runs and use a fresh working directory or a new seed")
    source = plan.sources(spec) + body
    print(f"{len(terminals)} oxide models, {len(plan.clocks)} clocks, {plan.time:g} ns", flush=True)
    if args.deck_only:
        (output / (tag + "_body.inc")).write_text(source)
        print("Wrote circuit and stimulus only. No transient was run.")
        return
    wave = runspice(tag, source, names, plan.time, args.step_ns)
    result = analyse(plan, spec, wave, terminals, image)
    result.update(
        d=d,
        mode=args.mode,
        spec=vars(spec),
        period_ns=args.period_ns,
        dynamic_elements=len(terminals) if live else 0,
        seed=args.seed,
        example=demo,
    )
    record.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(
        json.dumps(
            {k: result[k] for k in ("passed", "operations", "writes", "completions")}, indent=2
        )
    )
    if not result["passed"]:
        raise SystemExit("Signal or state check failed. Inspect the JSON report.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("build", type=Path)
    p.add_argument("--mode", choices=("infer", "live", "shared"), default="infer")
    p.add_argument("--seed", type=int, default=123)
    p.add_argument("--corner", choices=list(PVT), default="tt")
    p.add_argument("--period-ns", type=float, default=32.0)
    p.add_argument("--pulse-ns", type=float, default=640.0)
    p.add_argument("--step-ns", type=float, default=0.55)
    p.add_argument("--hi-us", type=float, default=15.0)
    p.add_argument("--lo-us", type=float, default=1.5)
    p.add_argument("--cap-ff", type=float, default=1.0)
    p.add_argument("--set-v", type=float, default=1.19)
    p.add_argument(
        "--reset-v", type=float, default=1.39, help="Magnitude of negative threshold in volts"
    )
    p.add_argument("--set-tau-ns", type=float, default=80.0)
    p.add_argument("--reset-tau-ns", type=float, default=80.0)
    p.add_argument(
        "--follow",
        action="store_true",
        help="Keep sampling after the nominal end of an isolated prediction",
    )
    p.add_argument("--deck-only", action="store_true")
    main(p.parse_args())
