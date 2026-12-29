# Verification ladder

## 1. Separate read behavior from programming

For a conductance model G(x), normalize the state x between the high-resistance and low-resistance limits. State the electrode sign. Use a time-dependent state equation to test programming, for example positive and negative voltage thresholds followed by saturation toward 1 and 0. A schematic with two constant conductances in separate runs exercises inference only.

Do not derive switching delay, retention or wear from a DC I–V curve. Keep temperature variation of the CMOS devices distinct from variation of the switching layer. Use actual pulse data for a timed performance claim. Where only a voltage benchmark is available, choose and label an assumed kinetic law and vary its parameters.

## 2. Challenge the access path

Program A, a complementary B and A again in a single transient. Include zeros, ones, alternating values and the maximum simultaneous load. Use old values deliberately different from the requested ones. Preserve charge, state and line histories through verify and inference. Sample all unselected devices when claiming a disturbance result. Report any subset explicitly.

Drive only the intended top pins in the final electrical test. During each pulse inspect the actual voltage across the selected material, the restricted current, and the worst transient across unselected devices. Check usable resistance windows on both members of the pair. An output at the correct logic level once does not establish write margin.

Force a stuck device and a marginal pulse. Test that retry has a bound, failure is observable, and an incomplete program is not presented as success. Distinguish logic-level injected faults from analog faults. Test that reset of the controller does not silently reload the model. A power cycle in an ideal nonvolatile state model is not physical retention evidence.

## 3. Check the complete inference route

Record selected word and group, feature vector, threshold, all comparator flags, winner, strobe and elapsed time. Report masked errors separately if later feedback hides them. Verify low and high levels against explicit input limits. Classify undriven, ambiguous, or incomplete waveforms as failures.

A feedback auto-zero circuit can oscillate in the sample interval even if its output eventually settles. Count threshold crossings away from edges and measure the stored node swing. Test reference kickback, slew and clock skew. A revised comparator requires a new physical extraction. Repeat limiting points with a smaller maximum time step.

## 4. Integrate energy at the supply boundary

Use the simulator's current sign convention, integrate every independent input rail once, and interpolate waveform boundaries. For ns and mA, V × mA × ns gives pJ. Do not add a regulated internal rail again when its upstream supply is already counted. Record active, idle, program, verification and retry energy separately. Split a burst by the real data-valid events. A model prediction error and a hardware discrepancy are different statistics.

For large sweeps, hold each virtual device's parameters fixed for an entire model run. Check a reduced simulator against a subset of the transistor waveforms. Keep time-domain failures visible even when all static votes agree.


### Query ordering and model updates

For variable-latency comparisons, keep the raw total clock count for all tested contexts. A threshold decision tree can minimize group visits by charging a full scan for a miss and only the prefix through the first hit for a success. See the [offline planning example](https://github.com/bally65/rram-cim-skill/blob/main/examples/threshold_plan.py). Test the chosen thresholds and tie-breaking at the lower and upper score boundaries. After tuning, use a second stimulus pattern where many sense channels switch together. Report passing pin examples separately from failures in wider sweeps.


### Completion strobes

Look for a valid strobe on every clock after acceptance, including clocks before the predicted end. A busy flag at the planned cycle can mean that a previous result was already emitted. If no completion was recorded, extend the same stimulus to a defensible cycle bound. Preserve the actual return value and time separately from internal comparator errors and the nominal timing check. For the example protocol, `scripts/completion.py` consumes a sequence of output bytes and uncertainty masks. Never apply the strobe interpretation to raw-byte reads.
