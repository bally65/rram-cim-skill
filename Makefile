PYTHON ?= python3
.PHONY: check rtl macro spice
check:
	$(PYTHON) skills/rram-cim/scripts/bit_demo.py
	$(PYTHON) -m unittest discover -s tests -v
	$(PYTHON) skills/rram-cim/scripts/cim_audit.py demo
	$(PYTHON) skills/rram-cim/scripts/pulse_pair.py
rtl:
	$(PYTHON) examples/rtl_demo.py
	$(PYTHON) examples/rtl_demo.py --compact
	$(PYTHON) examples/rtl_demo.py --tree
	$(PYTHON) examples/rtl_demo.py --single-ended
macro:
	$(PYTHON) layout/generate.py --d 4 --out build/macro4
	$(PYTHON) skills/rram-cim/scripts/cim_audit.py map build/macro4/electrodes.csv
spice:
	$(PYTHON) examples/pulse_test.py
