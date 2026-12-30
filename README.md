# RRAM compute-in-memory skill and hardware

A Codex skill, synthesizable controller and physical generators for studying rewritable resistive-memory inference. [繁體中文說明](README.zh-TW.md)

## Try the 128-byte predictor

**[Skill package](https://github.com/bally65/rram-cim-skill/releases/download/skill-2026-12-30/rram-cim.skill) · [Portable ZIP](https://github.com/bally65/rram-cim-skill/releases/download/skill-2026-12-30/rram-cim.zip) · [Offline interactive demo](https://github.com/bally65/rram-cim-skill/releases/download/skill-2026-12-30/bit-demo.html)**

Open the downloaded HTML in a browser and flip one weight. See which 37 of the 1,024 input pairs change winner, inspect the score tie and restore the original byte. The demo uses synthetic weights and runs offline in English or Traditional Chinese.

For Codex, extract the ZIP and place its `rram-cim` directory under `$CODEX_HOME/skills` (default `~/.codex/skills`). Preserve local edits if upgrading. To run without Codex, use Python 3.10+ from the extracted skill folder.

```sh
python3 scripts/bit_demo.py
python3 scripts/bit_demo.py --pair 3 4 --address 127 --bit 7 --json
```

> Use $rram-cim to reproduce the one-bit change. Explain the tie, check restoration for every input pair and tell me what still needs device measurements.

See the [worked example](skills/rram-cim/references/bit-demo.md) for packing and custom images.

## Hardware overview

The base design uses two independently selectable resistive devices per weight. The denser option uses a single device for each input-table bit, a shared reference row and paired projections. It programs a byte, checks two decision windows, retries once on failure, then uses the array for parallel binary similarity scores. The public exercises use generated data, so they can run without a language corpus.

**Scope.** This is a simulation and layout study. The oxide contacts are hypothetical, no hardware has been fabricated, and no fabrication price is established. A successful macro check does not certify a complete die or its endurance.

The [eight-feature build](docs/SINGLE_ENDED.md#eight-feature-example) addresses 1,024 binary parameters using 1,600 hypothetical oxide elements. Its balanced controller passed the configured CMOS geometry and digital timing checks. [Evidence and remaining limitations](docs/VALIDATION.md#balanced-eight-feature-implementation) distinguish this result from material and fabrication validation.

## Fabrication and pricing

The experimental TiOₓ stack still needs a supplier quote. The [fabrication guide](skills/rram-cim/references/fabrication.md) explains the required process changes and shows a separate HfO₂₋ₓ cost example. The [bilingual RFQ template](docs/quote-request.md) asks for a test array, an integrated prototype and alternative materials separately.

[Download the research release](https://github.com/bally65/rram-cim-skill/releases/tag/research-2026-12-30) for the source, installable skill and offline calculator. Open [the calculator](docs/fabrication-cost.zh-TW.html) locally in a browser. It uses the published 2027 IHP fees and has a Traditional Chinese interface.

## Try the checks

```sh
git clone https://github.com/bally65/rram-cim-skill.git
cd rram-cim-skill
make check
```

Python 3.10+ is enough for the checks above. They cover synthetic energy integration, incomplete traces, repeated state changes, disturbance, mapping failures and capacity accounting.

| Command | What it runs | Additional tools |
| --- | --- | --- |
| `make rtl` | Paired and single-ended controllers, multiple packed widths, full memory loading, byte overwrite, stuck-cell injection, all 1,024 contexts and 256 consecutive predictions | Icarus Verilog and vvp |
| `make spice` | A two-device SET/RESET experiment on one continuous state trace, including an intentionally weak pulse | NumPy and ngspice |
| `make macro` | A physical macro, research contact overlay and electrode-map audit | NumPy and gdstk |
| [Physical flow](docs/PHYSICAL.md) | Optional synthesis, detailed routing, extraction and connectivity checks with a local kit | SKY130 files, KLayout, Magic, Yosys and OpenROAD |

The geometry examples use a fixed 32-symbol alphabet. Only the four parameter tables contribute independent weights. The width is configurable.

| Features per embedding | Binary parameters | Image size | Hypothetical oxide devices |
| ---: | ---: | ---: | ---: |
| 4 | 512 | 64 B | 1,024 |
| 5 | 640 | 80 B | 1,280 |
| 6 | 768 | 96 B | 1,536 |

These counts describe the generated arrays. The routing, functional checks and operating envelope of the entire design must be evaluated separately. See the [pin protocol](docs/INTERFACE.md) for timing and the mapping between addresses, groups and lanes.

## Reduce the number of input cells

The [single-ended variant](docs/SINGLE_ENDED.md) stores 768 independent weights in 1,216 oxide elements, including a 64-device reference row. Its projected output weights retain complementary pairs. Run `python3 examples/rtl_demo.py --single-ended` for the three logic examples. The same document includes the physical layout and companion-byte checks.

## Verify a routed example

For an end-to-end starting point, follow the [four-feature tree build](docs/PHYSICAL.md#integrated-profiles-with-explicit-word-drivers). The [electrical example](docs/TRANSIENT.md) can change and restore one weight while observing the predicted symbol and every unselected oxide state. [Validation notes](docs/VALIDATION.md) distinguish digital coverage, physical routing and transient measurements.

## Install the Codex skill

Copy only the skill folder into a new location under the Codex skills directory. The rest of this repository is useful for the hardware examples.

```sh
dest="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$dest"
test ! -e "$dest/rram-cim" && cp -R skills/rram-cim "$dest/"
```

Example prompt

> Use $rram-cim to audit a rewritable crossbar. Show which weight count fits after routing, verify A → B → A, and compare energy per prediction on matched inputs.

The skill includes a [verification guide](skills/rram-cim/references/verification.md) and a [physical closure guide](skills/rram-cim/references/physical.md). You can also run the CLI directly.

```sh
python3 skills/rram-cim/scripts/cim_audit.py capacity --symbols 32 --features 6 --cells 1536
python3 skills/rram-cim/scripts/cim_audit.py energy --help
python3 skills/rram-cim/scripts/cim_audit.py rewrite --help
```

## Plan the score comparisons

Run `python3 examples/threshold_plan.py --d 6` to optimize the threshold ordering on a synthetic image. Use `--hex` with a compatible byte image to test another workload locally. The [interface notes](docs/INTERFACE.md) describe the read-count objective. Re-synthesize and recheck any controller changes before using the resulting schedule.

The [macro test](docs/TRANSIENT.md#isolate-the-read-circuit) exercises all eight sensing lanes just below and at each threshold. It is useful for detecting changes that a two-symbol inference might miss.

## Reuse

[MIT](LICENSE) covers the project code and documentation. External PDKs, third-party cell libraries, deck implementations, tools and their licenses are separate. The repository contains no personal simulation archive, trained weight image or third-party process library.
