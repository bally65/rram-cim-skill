---
name: rram-cim
description: Explore, design or verify rewritable resistive compute-in-memory arrays. Use for TiOx memristors, RRAM/ReRAM CIM, weight rewrites, energy and layout checks, or the 128-byte bit-flip example. 支援憶阻器存算一體、二值權重改寫、面積與功耗驗證。
---

# Rewritable RRAM compute in memory

## Reproduce the public bit-flip experiment

For a first look or a request to try the 128 B predictor, run `python3 scripts/bit_demo.py` from this skill folder. Add `--lang zh-TW` for Traditional Chinese or `--json` for all scores and changed pairs. For an interactive demonstration, offer [the offline explorer](assets/bit-demo.html) as a standalone file. It needs only a browser. The [worked example](references/bit-demo.md) explains ties, logical addresses, custom packed images and the limits of the model. Report the actual winner changes, including unchanged examples. Do not generalize a synthetic result to trained weights.

## Design or review a circuit

Start by separating three questions. Can the intended process be ordered within the budget? How many independent parameters survive the complete footprint? Can those parameters be overwritten and used by the same operating circuit? State separately which questions the evidence can answer.

Use the caller's real model, pin contract, process and baseline when supplied. Keep a working copy of prior evidence. For an unspecified starting point, the [reference architecture](references/architecture.md) describes a small differential array, a single-supply write path and shared sensing. It is an example, not a technology constraint.

## Work by the evidence needed

- For a fabrication request, use the [supplier checklist and worked example](references/fabrication.md). Verify the switching material, electrode access and minimum billable area. Price test structures, complete dies and alternate process stacks separately.
- For sizing, count logical bits, physical elements, addressable bytes, padding and independent weights separately. Include selectors, access to both polarities, sense channels, voltage generation, calibration, control, spacing, and routing. Test whole configurations. Treat unsupported material layers or an expired shuttle offer as conditions on any estimate.
- For write feasibility, use [rewrite and disturbance tests](references/verification.md). Exercise both directions on one live state. Trace the voltage across the memory film under simultaneous writes. Check every unselected element, both members of a pair, verification margins, error handling and subsequent inference. Keep modeled timing and measured device timing distinct.
- For a layout or area claim, consult [physical closure](references/physical.md). Preserve the functional candidate and every failed configuration. Show which layers are foundry-defined and which are conceptual. Record routed geometry, independent checks and reachability from external pins.
- For performance, integrate supply power over matched complete operations. State whether programming, waiting, and off-chip energy are included. Count only correct, settled operations. For variable-latency searches, divide total outputs by total elapsed time. Compare the same inputs against a matched digital reference.
- For reuse, run tests on a clean copy. Keep personal paths, credentials, raw user data, unlicensed process libraries and third-party binaries outside a publishable tree. Preparing a skill does not require any network upload.

## Local helpers

From this skill's directory, run `python3 scripts/cim_audit.py demo` for an offline sanity check. Use `python3 scripts/cim_audit.py --help` for the CSV contracts, then `python3 scripts/pulse_pair.py` to demonstrate a stateful rewrite and a deliberately failed write. They need only Python 3.10+. The examples use synthetic inputs.

If input tables and projection rows use different cell encodings, read the [architecture alternatives](references/architecture.md). Count reference devices separately. Verify a changed input weight and a changed projection weight in two independent tests, including readback of any logically adjacent cells sharing hardware.

For generated physical examples run `python3 scripts/route_audit.py PATH/TO/stage/shell`. It checks the saved evidence for address gaps, geometry errors, routing issues and post-extraction timing limits. It returns a nonzero exit code when listed checks fail. A clean audit still requires the actual waveform experiment.

Use the [threshold planning guide](https://github.com/bally65/rram-cim-skill/blob/main/docs/INTERFACE.md#recompute-an-ordering) to optimize the number of comparison groups. Preserve the integer output for every input, a deterministic tie rule and a finite worst-case depth.

The [companion hardware](https://github.com/bally65/rram-cim-skill) supplies a matching controller, an ideal device testbench and physical generators. Read its installation notes only for hardware work. Verify any alternative design's byte ordering and voltage conventions before reusing the helpers.

For a circuit review, end with the strongest supported operating point, its failure boundary, and evidence paths. Identify bounds that remain unknown. A successful simulation alone supplies neither manufacturing price nor endurance data.
