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

## Additional controller checks

For the public synthetic image at seed 123, each of the 1,024 distinct contexts was evaluated once. The following values are sums of prediction clocks with the ideal array. They exclude the separate feedback stream. There were no prediction mismatches.

| Features | Base or compact clocks | Tree clocks |
| ---: | ---: | ---: |
| 4 | 22,424 | 17,094 |
| 5 | 29,658 | 22,662 |
| 6 | 32,672 | 24,452 |

A separate integrated four-feature tree run yielded 3,504 mapped nets and 6,901 normalized circuit elements. Both geometry checks were clear. Its extracted slow-corner timing analysis at a 32 ns budget reported setup slack of 11.2083 ns, hold slack of 0.7336 ns and no flagged transition or load violations. The estimated minimum period was 20.79 ns. A typical-corner transient can still be run at a different period. A passing transient does not establish operation at that period over manufacturing corners.

The public base-controller electrical example with seed 123, typical models, 1.8 V, 25 °C and 20 ns per clock returned symbol 15 for pair 1. The 23-clock prediction consumed about 824 pJ in the simulation. This number describes that synthetic operation only.

The five-feature tree version passed the configured routed geometry checks after a VSS connection was moved onto metal 1. The original upper-metal rail could touch a signal via in the mirrored arrangement even when geometric spacing checks were clean. The updated version matched 4,023 nets and 7,944 normalized circuit elements. Rebuilding the macro and merging the same routed digital placement reproduced the extracted circuit byte for byte. The five tested digital timing corners showed positive slack at 32 ns and no flagged slew or load violations. These checks do not verify material switching.

## Independent input cells

The three single-ended input variants passed logic tests using seed 123. Each checked 1,024 distinct contexts and a separate 256-symbol stream. The regression also swept all 256 byte values at one address while verifying the companion byte.

| Features | Explicit writes including accessible references | Readbacks | Prediction clocks for 1,024 input pairs |
| ---: | ---: | ---: | ---: |
| 6 | 741 | 1,286 | 24,452 |
| 7 | 817 | 1,409 | 28,498 |
| 8 | 897 | 1,537 | 20,518 |

The 6-feature single-ended layout passed both routed and independent geometry checks. The connectivity comparison matched 4,097 nets and 8,096 normalized circuit elements. All five tested digital timing corners had positive setup and hold slack at 32 ns under the assumed macro timing. Regenerating the macro and merging the same routed digital design reproduced the extracted network.

The seven- and eight-feature layouts also passed standalone macro checks. Those checks establish the drawn array geometry and extracted CMOS selector connections. Full-tile results are reported separately below.

## Eight-feature analog calibration

One isolated macro sweep checked both input orientations across all 16 match thresholds, with eight sensing lanes per aperture. The original configuration produced 5 errors in 256 binary decisions. Adjusting the resistor lengths and changing the final output return to metal 1 brought that particular test to 0 errors in 256 decisions. A separate sweep placed all eight lanes immediately below, then at, each threshold. It also returned 0 errors in 256 decisions. These nominal cases used 1.8 V, 25 °C and 20 ns per clock.

The example's `reference` eight-feature placement was routed using the optional global congestion allowance. Its final detailed and independently checked geometry were clear with two added physical-only well contacts. The transistor-network comparison mapped 4,597 nets. There were 25 reported slew or load violations at the cold slow corner. Alternative drive strengths must be judged from their own reports. The reference case is not an electrical signoff.

The input reference row has separate coverage. On the six-feature example the two input legs were evaluated at both array boundaries and across four threshold codes. All 128 expected lane values were observed under nominal external control of the macro. This check excludes controller timing.

An additional test of the original four-feature base profile used one continuous electrical transient. With synthetic seed 123, changing one bit at address 33 switched the prediction from 15 to 8 and restoring the byte recovered 15. None of the 1,008 untargeted devices crossed a state boundary. This is a demonstration of the configured dynamic model. No hardware endurance is implied.

## Balanced eight-feature implementation

The balanced eight-feature build reached zero final detailed-route findings and zero geometry findings in the configured independent CMOS deck. The transistor comparison matched 4,601 networks and 9,114 normalized elements. The drawn CMOS contains 10,543 MOS transistors, 23 resistor segments and nine metal capacitors. The application image uses 512 single input elements and 1,024 projection elements. Another 64 devices hold references. All oxide contacts are experimental markers.

The supplied generator and integrated flow were run end to end again with the same local kit. The new routed DEF and extracted transistor network matched the corresponding research files byte for byte. The one-tile area experiment is conditional on the historical template, the indicated open-source process stack and a separate hypothetical device layer.

The reference analysis used extracted interconnect with a 32 ns period budget and an estimated analog timing interface. The temperature and supply values describe the logic library used in each row.

| Corner | Supply | Temperature | Minimum period | Setup slack | Hold slack | Reported transition or load failures |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Typical | 1.80 V | 25 °C | 15.52 ns | 16.4834 ns | 0.3250 ns | 0 |
| Slow | 1.60 V | −40 °C | 23.74 ns | 8.2601 ns | 0.6491 ns | 0 |
| Slow | 1.60 V | 100 °C | 21.62 ns | 10.3841 ns | 0.7430 ns | 0 |
| Fast | 1.95 V | −40 °C | 13.29 ns | 18.7095 ns | 0.1159 ns | 0 |
| Fast | 1.95 V | 100 °C | 13.20 ns | 18.8002 ns | 0.1252 ns | 0 |

These values concern the digital timing model. The analog decision margins and programming time depend on additional device assumptions. For the calibrated macro, a fixed-seed conductance perturbation with log standard deviation 0.03 gave 0 errors in 256 decisions. A second run with log standard deviation 0.08 and the same seed gave 2 errors in 256 decisions. A single seed is insufficient to infer a yield.

## Limit of the seven-feature trial

The seven-feature macro and digital functional tests passed. One integrated placement had a clean geometric check but unresolved slow-corner slew and load warnings. A second driver-sizing experiment still had a metal-2 short between two threshold-control nets after the router's final iteration. Neither implementation is counted as a fully qualified operating point. This does not apply to the separately placed balanced eight-feature design.

The working example uses a seven-bit application byte address and at most sixteen active input features per matrix column. This sets a limit of 128 application bytes or 1,024 single-bit coefficients for this interface. It is not a universal physical density bound.
