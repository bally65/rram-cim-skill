# Differential array reference

## What is stored

For an alphabet of A symbols and d features per symbol, two embedding tables U, Z and two output projection tables P, Q each hold A × d independent binary parameters. The count is 4Ad. At inference only the latter 2Ad are simultaneously scored. The first two tables select features. Packing a differential bit into two devices consumes twice the logical storage, plus any padding.

For context (x, z), use the concatenation of U[x] and Z[z]. For output y compare against P[y] followed by Q[y]. If k of N = 2d binary positions match, the signed dot product is 2k − N. Break ties deterministically, for example at the smallest output index. Exhaustively check the chosen rule when the context space is small.

Two opposite conductances terminate on the same column. Driving the branch indexed by a feature bit to the read voltage makes the voltage increase with the number of matches. In the ideal linear, unloaded limit,

```
Vcolumn / Vread = [N GL + k (GH − GL)] / [N (GH + GL)]
```

With selectors, source resistance, charge injection or nonlinear I–V curves, solve the network. Build threshold voltages from calibrated adjacent score levels. Include a row for testing single-word readback and a high and low window for verification. Model the common reference impedance when sensing multiple columns simultaneously.

## One example of a write-capable cell

Two complementary transmission gates select the two devices independently. Each transmission gate uses an nMOS and a pMOS. This 4T2R cell can pass both rails more effectively than two nMOS selectors. Check both polarities at process and temperature corners. Other cells can be preferable if the stack switches with less headroom.

A controller can precharge the bitlines, isolate other groups, reset the selected pair, then set one member per stored bit. Separate write phases prevent unintentional current paths. Provide compliance with a sized driver or a qualified limiter. A sized output transistor alone does not establish a hard current clamp. Verify worst-case current against the device limits.

The model may be programmed in row-major order while the projection is stored by output column. A common arrangement uses 32 columns, four interleaved groups and eight lanes. Map the physical column to 4 × lane + group. Read groups in increasing order and prioritize the least-numbered passing lane. For widths that do not divide eight, account for the number of extra reads and the actual bit packing, including unused locations.

## Source material

- [Kim et al., 2021](https://doi.org/10.1038/s41467-021-25455-0) report a passive Al₂O₃/TiO₂₋ₓ array. Its pulse distributions and read nonlinearity are useful references. They do not characterize the CMOS selectors in this example.
- [VTEAM](https://doi.org/10.1109/TCSII.2015.2433536) is a voltage-threshold modeling framework. Label the chosen state law and any independently chosen time constants.
- [SkyWater ReRAM process notes](https://foss-eda-tools.googlesource.com/skywater-pdk/libs/sky130_fd_pr_reram/%2B/8e129b20f1c8b3e5d01b133ec132da560c05dc7e/docs/background.rst) describe a hafnium oxide implementation. Check the actual stack and supported layers before drawing fabrication conclusions.
