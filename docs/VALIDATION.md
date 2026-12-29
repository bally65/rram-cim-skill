# Validation notes

The public regression uses a deterministic synthetic fixture. All four binary tables are generated independently. A separate integer scorer supplies the expected outputs. The controller sees the selected data through an idealized differential array model.

| Test | D = 4 | D = 5 | D = 6 |
| --- | ---: | ---: | ---: |
| Addressable bytes | 64 | 80 | 96 |
| Successful explicit write commands | 577 | 657 | 737 |
| Raw reads | 769 | 897 | 1,025 |
| Exhaustive context checks | 1,024 | 1,024 | 1,024 |
| Consecutive feedback predictions | 256 | 256 | 256 |
| Injected stuck-device cases | 1 | 1 | 1 |

The logical clear sweep and intentional failure are additional commands. Base and compact controllers should produce identical predictions. A passing logic test does not characterize switching voltages, disturb, route delays or energy. The programming example uses a separate two-device electrical simulation. Compare the supplied state transitions with those from your device kit before transferring the design.

The standalone default four-feature macro has 2,838 transistors, 15 resistor sections, nine explicit metal capacitors and 1,024 proposed contact pairs of electrode terminals. The proposed film is absent from the standard CMOS process deck. Changing the supported material, timing or selector topology requires a new verification run.

## Routed example with four features

One integrated run of the base controller used the historical one-tile pin pattern, 32 ns timing budget, 0.69 placement density and two router threads. A metal-3 blockage protects the upper bias wiring that extends into the row-pin channels. The routed design had an empty OpenROAD violation list and zero findings in the configured independent CMOS geometry check. Extraction matched 4,092 nets and 7,977 normalized circuit elements. The check includes all 1,024 electrode anchors.

The slow-corner timing report still flagged transition and capacitive-load limits on some nets, despite positive setup and hold slack at the specified period. This is research evidence for one routing run. It does not certify the electrical limits, material, fabrication cost, lifetime or a maximum clock. Inspect the terminal sections of each generated route log, including all electrical warnings. The analog Liberty timing values are estimates.
