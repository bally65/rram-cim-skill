# Replaying the extracted circuit

The optional experiment uses the routed chip's MOS transistors, resistor and capacitor geometry and extracted capacitances. Only the power supply, reset, external digital pins and the initial memory states are supplied. The expected classifier outputs never drive internal electrical nodes.

## Local inputs

Complete the [physical flow](PHYSICAL.md) first. Use a compatible SKY130 device library, ngspice with KLU, Python and NumPy. Only run simulation decks and technology scripts you trust. Keep all process libraries in the ignored build directory or your own kit.

The include file for the typical corner is `build/checked/pdk/models_tt.sp`. It must expose the BSIM model bins used by the transistor cards. They are named `sky130_fd_pr__<type>__model` with the appropriate bin suffix. The four types are `nfet_01v8`, `pfet_01v8`, `nfet_01v8_lvt` and `pfet_01v8_hvt`.

If you use the corresponding split [SKY130 primitive models](https://github.com/google/skywater-pdk-libs-sky130_fd_pr), the optional helper reads a local LOD parameter file and three files per device. For each type supply `<type>__mismatch.corner.spice`, `<type>__tt.corner.spice` and `<type>__tt.pm3.spice` with or without the `sky130_fd_pr__` prefix. Repeat `--source` for additional directories. Files must come from one compatible revision.

```sh
python3 examples/prepare_models.py --build build/checked --corner tt \
  --lod /path/to/lod.spice --source /path/to/device/files
```

The helper flattens a specific nominal model structure, drops nested includes and uses zero local mismatch. It writes an input digest list next to the include. Check the parameter definitions before applying it to another revision or to a different device library. The example does not perform statistical transistor mismatch analysis. A previously prepared compatible include is also accepted.

## Test a prediction

```sh
python3 examples/extracted.py build/checked --mode infer --period-ns 20
```

A deterministic synthetic fixture initializes the electrodes. The inference run freezes their conductance states during reading. It checks all expected eight-bit comparator decisions and the final output. Add `--deck-only` to write a circuit body with stimuli without running ngspice. Use a new build or another seed when repeating an experiment. The seed controls the entire image.

## Change a prediction and restore it

```sh
python3 examples/extracted.py build/checked --mode live \
  --period-ns 20 --pulse-ns 640 --step-ns 2
```

The script finds a single projection bit that changes the winner for one input pair. It predicts once, programs the modified byte, verifies and reads it, predicts again, restores the byte, reads it and predicts a third time. All memory states evolve in one transient. The sample gap and driver setup are part of the experiment. Each programming command uses a one-tick configuration and stretches three clock slots. The controller can retry on failure. This test expects success on the first attempt and fails on any extra attempt or invalid read.

A successful live run requires correct output and sense samples, all selected states within 0.10 of their binary targets and no untouched state shifting by more than 0.02 in the saved trace. A valid byte alone may hide a weak programmed cell. For one independent failure test, increase the assumed time constants with `--set-tau-ns 800 --reset-tau-ns 800`. Keep the same seed in a second build for a controlled comparison.

## Interpret the output

Look in `build/checked/sim/` for the circuit, log, time series and JSON results. A live run can take much longer than the digital regression and produce hundreds of megabytes of data. The voltage is fixed for each corner. The power integral covers the selected action, excludes the off-chip pulse generator and averages digital and analog core current. Hardware predictions require independent calibration against the intended physical stack.

The local model uses a two-terminal threshold state law. The speed coefficients, conductance bounds, forming state, device capacitance and high-field clipping are research assumptions. Use `--help` to inspect the parameters. A 640 ns simulated slot does not establish a switching time for a real oxide film. The post-layout circuit includes lumped parasitic capacitances. Metal voltage drop, distributed interconnect, package effects, yield, noise, endurance and retention need dedicated tests.

## Different input and projection encodings

For the [single-ended option](SINGLE_ENDED.md), `--mode shared` searches for an input bit that changes the selected output, programs its byte, checks its companion and reverses the edit. The initial states include a conditioned reference row. Use `--mode live` to change a projection instead. Both expose only pins, the supply and initial conditions to the simulator.

For the eight-feature macro the reference fractions are adjusted by a linear term 0.016 × (1 − 2u), where u = (index + 0.5)/16 for index 0 through 15. The final sense channel returns its output through metal 1 to reduce coupling to the relocated sampling node. These settings apply to this model and layout. Check the threshold sweep again for any new device measurements.

## Isolate the read circuit

With the macro checks and local model include in place, two independent schedules can test every physical comparator threshold. They use synthetic score patterns and directly drive the analog macro. The mixed schedule distributes different scores over the lanes. The simultaneous schedule sets all eight lanes one score below the boundary, then exactly on it. Both exit unsuccessfully on any wrong or weak bit.

```sh
python3 examples/transfer_sweep.py build/checked --pattern mixed
python3 examples/transfer_sweep.py build/checked --pattern simultaneous
```

Adjust `--corner`, `--period-ns`, `--seed` and `--sigma` to stress assumptions. Sigma is the log standard deviation of a fixed per-device conductance multiplier. One seed cannot establish yield. Report the comparator output separately from the raw bitline voltage because auto-zero and switching transients affect the decision.

## Actual completion time

The checked schedule is an integer reference. A different comparator decision can shorten or lengthen the analog search. Use `--mode infer --follow` to keep the external clock running beyond the planned return. Read `completions` in the result to distinguish an early or late correct symbol from a wrong symbol or an unobserved flag. A correct symbol with an incorrect internal decision still fails the strict regression. Energy to the first observed flag is listed separately from the planned measurement window. Do not use a failed check as a supported operating point.
