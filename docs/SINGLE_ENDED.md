# Single-ended input tables

For a binary character predictor, the two input tables only need one byte at a time. In this configuration each switchable element in an input-row pair holds a separate logical bit. A shared, programmed reference row supplies the opposite current path. The projection matrix keeps complementary pairs so that all selected rows can contribute to a match count in one read.

## Counting the physical devices

Let D be the number of binary features for each input symbol. Each physical row has 32 pairs. D rows store independent input cells, one row holds the references and 2D rows hold paired projection weights.

| D | Application bits | Bytes | Single input cells | Reference devices | Projection devices | Total devices | Rows |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 6 | 768 | 96 | 384 | 64 | 768 | 1,216 | 19 |
| 7 | 896 | 112 | 448 | 64 | 896 | 1,408 | 22 |
| 8 | 1,024 | 128 | 512 | 64 | 1,024 | 1,600 | 25 |

Applying two devices to every weight in the 768-bit case would need 1,536 devices. The new arrangement saves 320 devices, including the cost of the reference row. It introduces a new dependency on reference stability, read margins and separate write control of both legs.

The larger rows in this table describe generated macro sizes. A successful full-tile result at one width never proves full-tile operation at another width. See [validation](VALIDATION.md).

## Address map

Write addresses refer to application bytes. Each byte selects one group of eight lanes. The input half uses two different logical addresses per physical pair. In a given column, toggling address bit 2 selects its companion input. After writing one input, read the companion and check that the other state has remained unchanged. Individual programmed states are high for a stored one. A matrix bit still uses two opposing states.

In the electrode CSV, `physical_group` is four times the physical row plus column modulo four. `address` and `bit` locate the application bit. The `role` column separates inputs, references and projections. Four reference entries in the address space after the application image are bookkeeping labels. Access to those labels is profile-specific.

For D = 6 the input tables are packed as 4 + 2 bits per symbol. D = 7 uses 4 + 2 + 1 bits. D = 8 stores a complete byte per symbol. Predictions keep the same integer meaning in every layout. The seven-feature variant uses extra read cycles.

## Initialization and writes

All variants accept the [normal command interface](INTERFACE.md) with the following initialization rules.

- Command `0x10` programs all four reference bytes to their known state before clearing the application bytes. Program the application image afterwards.
- At D = 6, raw addresses 96 through 99 also allow reading or programming a reference. A request to write nonzero reference data returns an error.
- At D = 7 or 8, command `0x04` with the group in `uio_in[1:0]` conditions one reference byte. The application addresses remain available to the predictor.
- For an input write only one side is connected during reset and set. The other set slot is inactive for that row. A projection write resets the pair and then enables each polarity in turn. The controller checks two sense thresholds before reporting success.

The examples assume a preformed memory. Electrical forming, exact write compliance, retention and endurance require device measurements. A reference failure could affect multiple input bits. Testing only the chosen output symbol can hide that failure.

## Reproduce the checks

Run from the repository root with an empty output directory.

```sh
python3 examples/rtl_demo.py --single-ended --d 6 7 8
python3 layout/generate.py --single-ended --d 6 --out build/input6
python3 skills/rram-cim/scripts/cim_audit.py map build/input6/electrodes.csv
python3 skills/rram-cim/scripts/cim_audit.py capacity --symbols 32 --features 6 --cells 1216 --single-ended
```

For the optional physical flow, supply the local kit variables described in [PHYSICAL.md](PHYSICAL.md).

```sh
python3 layout/generate.py --single-ended --d 6 --out build/tile6 \
  --tt-def /path/to/one-tile.def --tech /path/to/kit/tech
bash flow/close_tile.sh build/tile6
python3 skills/rram-cim/scripts/route_audit.py build/tile6/stage/shell
```

Once the local device include is prepared, the [extracted example](TRANSIENT.md) accepts `--mode shared`. It changes and restores an input weight, reads the other logical byte and checks every saved state. As with the paired example, this test initializes the reference states before running the transient. The full clear and reference command paths are exercised separately by the digital regression.

## Eight-feature example

To inspect the D = 8 array without a foundry kit, install the Python requirements and generate the standalone macro in a new directory.

```sh
python3 -m pip install -r requirements.txt
python3 layout/generate.py --single-ended --d 8 --out build/single8
python3 skills/rram-cim/scripts/cim_audit.py map build/single8/electrodes.csv
```

The map should report 1,024 addressed bits, 512 input devices, 1,024 projection devices and 64 references. Compare `build/single8/cells/slimD8.gds` with `build/single8/cells/slimD8_ox.gds`. Only the second file has the 1,600 research markers on layer 201/0. Both files describe the array macro. Full-tile routing and verification are separate steps.

The balanced implementation is the default for D = 8. It depends on the same template, synthesis configuration and standard cells as the reference build. Review [the physical inputs](PHYSICAL.md) before starting.

```sh
python3 layout/generate.py --single-ended --d 8 --out build/tile8 \
  --tt-def /path/to/one-tile.def --tech /path/to/kit/tech
bash flow/close_tile.sh build/tile8
python3 skills/rram-cim/scripts/route_audit.py build/tile8/stage/shell
```

The 7-bit interface covers 128 application bytes. One additional physical row holds four reference groups that can be conditioned through a separate command. The 1,024 parameters are independent 1-bit entries. A model with other dimensions or precision needs its own mapping and verification.
