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
