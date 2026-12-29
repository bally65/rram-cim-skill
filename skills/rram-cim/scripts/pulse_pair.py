#!/usr/bin/env python3
"""Illustrative rewrite model for one differential bit, with no PDK dependence."""

import json
import math


def evolve(x, voltage, ns, *, set_v=1.19, reset_v=1.39, tau_ns=80.0, scale=0.2):
    """Exact constant-voltage solution for a saturating quadratic rate example."""
    if not all(map(math.isfinite, (x, voltage, ns, set_v, reset_v, tau_ns, scale))):
        raise ValueError("Inputs must be finite")
    if not 0 <= x <= 1 or min(tau_ns, scale, set_v, reset_v) <= 0 or ns < 0:
        raise ValueError("Invalid state, duration or kinetic parameter")
    if voltage > set_v:
        goal, overdrive = 1.0, voltage - set_v
    elif voltage < -reset_v:
        goal, overdrive = 0.0, -voltage - reset_v
    else:
        return x
    rate = min(overdrive / scale, 3.0) ** 2 / tau_ns
    return goal + (x - goal) * math.exp(-ns * rate)


def cycle(states, bit, drive, ns=640.0):
    # Voltages here are ACROSS the film, not requested power-supply values.
    state = [evolve(x, -1.65, ns) for x in states]
    state[bit] = evolve(state[bit], drive, ns)
    return state


def demo():
    a = [1.0, 0.0]
    b = cycle(a, 1, 1.60)
    c = cycle(b, 0, 1.60)
    weak = cycle(c, 1, 0.95)
    if not (b[1] > 0.9 and c[0] > 0.9 and weak[1] < 0.1):
        raise RuntimeError("Unexpected synthetic state trace")
    return dict(
        scope="Synthetic pulse kinetics. No measured latency or endurance.",
        initial=a,
        write_one=b,
        write_zero=c,
        insufficient_headroom=weak,
    )


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
