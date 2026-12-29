# Rebuilding the physical example

## Standalone generator

The generator uses the open SKY130 layer numbering, a 5 nm layout grid and the metal-1 to metal-4 routing stack. It places transistor selectors, source drivers, a four-way column multiplexer, gated read supply and reference divider, resistor-string DAC and eight auto-zero comparators with individual metal capacitors. It defaults to a 0.25 µm second-stage nMOS channel and a −0.02 shift of the ideal DAC fractions. These are experiment settings, not silicon characterization.

Run from the repository root in an empty output directory. No PDK download is performed.

```sh
python3 -m pip install -r requirements.txt
python3 layout/generate.py --out build/test4 --d 4
python3 skills/rram-cim/scripts/cim_audit.py map build/test4/electrodes.csv
```

- `cells/ram4.gds` holds the drawn CMOS geometry. The name changes to `slim5` or `slim6` for the packed variants. The optional taller view for those widths uses `--tall`.
- `cells/*_ox.gds` adds the proposed oxide contacts on research layer 201/0. A marker is never treated as an ordinary shorting via. The base and upper electrodes must be manufactured with a separately supported process.
- `electrodes.csv` provides the bit address, polarity and coordinates. `summary.json` separates macro area from any chip-level claim.
- `stage/shell` contains LEF, a timing interface estimate, CDL pin order and the digital wrapper. The macro Liberty delay is an assumed interface budget. It must be checked using transient waveforms.

## Optional local checks

Use a technology kit you are authorized to use. Install `requirements-check.txt`, Magic and a working Python interpreter. Set `MAGIC_TECH` to an absolute path. The `--tech` directory must provide the Python deck runner and a configured flat SKY130 DRC deck named `flat.py`. This option runs those local programs. Review them before use.

```sh
export MAGIC_TECH=/path/to/sky130A.tech
python3 layout/generate.py --d 4 --out build/checked --tech /path/to/kit/tech --tt-def /path/to/one-tile.def
```

The generator preserves a symlink to the supplied technology directory within the ignored build workspace. The one-tile option expects the historical 161 × 111.52 µm outline with 39 legal rows, 338 sites per row and the existing TT pin pattern. Verify the generated row cuts if your template differs. A successful macro check does not imply that the controller fits alongside it.

## Integrated routing

The project-specific flow uses the following layout inside the external kit. The supplied reference shell is intended for a toolchain with Yosys including ABC, OpenROAD, Magic, Python KLayout and the open SKY130 HD cells. The integrated flow calls `python3`. Use the same active environment for all steps.

| File in the kit | Purpose |
| --- | --- |
| sky130_fd_sc_hd.tlef, sky130_fd_sc_hd_merged.lef | Technology and cell abstracts |
| sky130_fd_sc_hd.gds, sky130hd.cdl | Cell masks and transistor schematics |
| ss_n40C_1v60.lib | Slow-corner placement and timing |
| setRC.tcl, rcx_patterns.rules | Wire RC and extraction patterns |
| def2stream.py, sky130hd.lyt | Merge routed DEF and GDS cells |
| klayout_drc.py, flat.py | Independent CMOS rules |

```sh
export TT_LIB=/absolute/path/to/sky130_fd_sc_hd__tt_025C_1v80.lib
export YOSYS=yowasp-yosys
bash flow/close_tile.sh build/checked
```

For the compact controller set `PROFILE=compact`. Use `DENSITY`, `PERIOD` in ns and `THREADS` to adjust the placement experiment. Reuse a fresh directory for a new run. Physical closure varies with the tools, seed, width, pin placement and deck. A non-empty detailed-route violation list is a failure. The final checks include a polygon XOR after flattening, an independent open-rule check, base-device extraction, electrode enclosure and a full terminal-multiset comparison against the controller CDL and generator schematic. The special material stack remains outside the CMOS rules.

The PDK and tool inputs are intentionally separate. The reference setup uses [OpenROAD-flow-scripts](https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts/tree/67451f6d240b9b2f66367c4e80b6fbc99d8d62b9/flow/platforms/sky130hd), the corresponding flow utilities and [HD corner libraries](https://github.com/efabless/skywater-pdk-libs-sky130_fd_sc_hd/tree/5a42fd01a0eeb2338340438443c7062e198d97a4/timing). In that setup the RC patterns are the adjacent sky130hs template, an approximation. The flat deck configures FEOL checks and flat mode. [Open PDKs](https://github.com/RTimothyEdwards/open_pdks) provides Magic technology support. No third-party library or process file is distributed here.

## Switching assumptions

The model uses the average positive and negative threshold magnitudes reported by [Kim et al.](https://doi.org/10.1038/s41467-021-25455-0) for a different passive Al₂O₃/TiO₂₋ₓ array. Their thresholds refer to specific pulses and a conductance-change criterion. They are indicative stress points, not guaranteed programming voltages. The example uses a saturating quadratic threshold law with a chosen 80 ns time constant at 0.2 V overdrive, 15 / 1.5 µS conductance endpoints and 1 fF per device. Switching time, device current limit, high-field conductance, retention and endurance require independent characterization.

Read current follows an odd cubic below 0.25 V. The high-field extension caps the normalized conductance for numerical experiments. The ideal electrode demonstration is independent of the fabricated selector headroom. The state equation can be explored without a PDK using `make spice`. Never use it alone to predict chip power or to select lab programming conditions.

## Integrated profiles with explicit word drivers

Use a fresh build and the same local inputs as above. The `--tree` profile uses a mirrored array, a separate inverter per word-select signal, protected capacitor footprints, and electrical repair with global wire estimates. At width 6 the router may also use verified empty gaps between source rails. The `--guarded` four-feature alternative keeps binary search and reserves a row above the macro for pin access. The profile file selects the appropriate RTL and flow.

```sh
python3 layout/generate.py --d 4 --tree --tech /path/to/kit/tech \
  --tt-def /path/to/one-tile.def --out build/tree-check
bash flow/close_tile.sh build/tree-check
python3 skills/rram-cim/scripts/route_audit.py build/tree-check/stage/shell
```

The final audit returns an error for unresolved physical or timing checks. It independently reads the geometry report, detailed routing result, extracted timing section, terminal mapping and connectivity map. It also records SHA-256 digests of the files used. A map on disk cannot prove the original connectivity comparison is current. Re-run the flow when changes are made. These checks do not include foundry qualification of the research layer.

For a local device library, see the [post-route test](TRANSIENT.md). Use the 4-feature profile as a starting point. The 5- and 6-feature layouts place more pressure on the available routing channels. Changing a tool, the kit, RTL parameters or floorplan can change closure.

## Eight-feature routing experiment

The eight-feature example uses `--single-ended --d 8`. The floorplan shifts the sampling contact on the last channel to clear the power stripe, and places two extra well contacts beside the first pair of digital rows. The routing script allows imperfect global guides so the detailed router can attempt to resolve the remaining conflicts. It still checks the final wire violations, merged geometry and the netlist. A completed route with a non-empty electrical violation list is not closed.

The default `EIGHT_DRIVE=balanced` adds two output-strength adjustments to the extended version. The optional alternatives are `reference`, `buffered`, `sized`, `fanout` and `extended`. These alternatives probe the effects of resizing weak gates and buffering long connections. The gate-level changes are specific to the example netlist. The script checks the identity of each modified cell. If a cell differs, regenerate your drive changes from the actual timing report. Inspect the power and ground connections even for successful detailed routes. See the [validation notes](VALIDATION.md) for supported claims.
