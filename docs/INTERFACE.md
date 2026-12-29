# Digital pin protocol

The RTL uses a synchronous active-low reset. Deassert reset after three clocks with zero input commands. Keep `ena` high for the operation. Present a command at an idle rising clock edge, then return both input buses to zero. Pulses and sensing are separate internal phases. Logic simulation always starts by loading the array.

| ui_in | uio_in | Operation |
| --- | --- | --- |
| 0x80 OR byte address | data | Program a complete byte, then check the low and high verification windows |
| 0x20 | byte address in bits 6 to 0 | Raw byte read |
| 0x10 | 0 | Sweep the addresses to write logical zeros, with verification |
| 0x08 | width code | Set the write pulse length |
| 0x40 OR x | z | Predict one next character |
| 0x60 OR x | z | Predict continuously until reset or `ena` is dropped |

x and z are 5-bit indices. Address 0 is the first byte. With d = 4, 5 or 6 the packed format uses 64, 80 or 96 bytes. The synthetic fixture generator in `examples/fixture.py` is the executable packing specification.

Except during a raw-byte return, `uo_out[7]` is a completion strobe, `uo_out[6]` means busy, `uo_out[5]` means failure and `uo_out[4:0]` is the predicted symbol. Sample the raw byte after the second rising edge following acceptance (three clocks including acceptance). The following edge returns to idle. Read errors and data share the same eight pins, so check bounds before reading. For a write, wait for the completion strobe and check the error bit, then allow the controller to return to idle.

The reset default is 16 clocks per programming pulse. The base controller accepts 0 through 15 for 1 through 16 clocks. In the compact version 0 selects one clock and any other code selects 16. Pulse voltages and durations require a characterized stack. Sending a clock-stretched pulse in a simulation must also be reflected in the energy integration and latency.

Each physical row holds 32 logical bits with independent word selects for the two polarities. Group g in 0..3 and lane b in 0..7 select column 4b+g. Programming resets both members, then sets the appropriate member per bit. Check both low and high decision thresholds. On failure the controller makes one further attempt and reports an error if that also fails. A write can partially corrupt the requested byte on failure. There is no transactional rollback.

During inference the controller reads U and Z, then performs a bit-by-bit search for the largest score across groups. It visits the smallest candidate indices first, stopping a threshold search on the first hit. For d = 5 or 6, each embedding uses a base read and a second read for the remaining bits. The number of cycles depends on the input. Dividing the nominal clock by a fixed phase count gives an incorrect average.

## Bounded threshold tree

The optional tree controller uses the same packed image and pulse settings as the compact controller. The first thresholds for 4, 5 and 6 features are 7, 8 and 9 matches, respectively. A hit stores the first passing symbol and selects a higher branch. A miss requires all four groups to fail before selecting a lower branch. At a leaf, the stored symbol is the lowest-index candidate at the maximum score. For the all-zero case the initial winner is 0.

The score intervals form a fixed tree of at most five levels. The search order was chosen to reduce the number of group reads on representative scores. The mapping stays correct for other images, though their latency may differ. The same four registers count pulse ticks during writes. The integer evaluator in `examples/queries.py` exposes every group, threshold and expected comparator byte. The regression checks individual prediction latency against that independent schedule for every input pair.

## Recompute an ordering

Use `python3 examples/threshold_plan.py --d 6 --depth 5` for a reproducible example. With a different image pass `--hex path/to/image.hex`, using one packed hexadecimal byte per token. The output lists the root threshold, the miss and hit child of each node, and group counts for the synthesized and proposed trees. Child zero ends the search.

The dynamic program covers an integer interval with a fixed remaining depth. For each feasible threshold, it sums the immediate number of group visits and the optimum costs of the two smaller score intervals. It rejects branches that cannot represent all integer outcomes within the remaining depth. Workloads assign equal weight to each of the 1,024 input pairs. The objective includes early exit after a hit. This procedure does not optimize transistor delays, power or prediction quality.

The planner verifies the chosen tree with a separate scan. A depth cap of five is used by the example controllers. A changed image can use the original logic without recompilation. To change the actual tree, update the corresponding root and transition table in both RTL and the checking model, then re-run the regression and the integrated flow.
