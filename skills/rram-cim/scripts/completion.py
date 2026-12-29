"""Locate a predictor's actual completion cycle in an output-bus trace.

Each sample is a tuple of (8-bit bus, weak-bit mask), starting at the command
acceptance clock. Call only for inference. Raw memory data uses all eight bits.
"""


def find_completion(samples, planned_cycles, expected_symbol):
    """Separate occurrence, timing, data and validity. Never fill missing cycles."""
    if planned_cycles < 1 or expected_symbol not in range(32):
        raise ValueError("Bad predicted latency or symbol")
    first = None
    unsteady = []
    count = 0
    for count, (bus, weak) in enumerate(samples, 1):
        if bus not in range(256) or weak not in range(256):
            raise ValueError("Expected 8-bit bus and validity mask")
        if first is not None:
            continue
        if weak & 128 or ((bus & 128) and weak):
            unsteady.append(count)
        if bus & 128 and not weak:
            first = dict(
                actual_cycle=count,
                status=bus,
                symbol=bus & 31,
                valid=(bus & 224) == 192,
                expected=(bus == 192 + expected_symbol),
            )
    if not count:
        raise ValueError("No samples")
    if first is None:
        return dict(
            seen=False,
            observed_cycles=count,
            planned_cycles=planned_cycles,
            unstable_flags=unsteady,
            ok=False,
        )
    delta = first["actual_cycle"] - planned_cycles
    return dict(
        **first,
        seen=True,
        observed_cycles=count,
        planned_cycles=planned_cycles,
        cycle_delta=delta,
        unstable_flags=unsteady,
        ok=first["expected"] and delta == 0 and not unsteady,
    )
