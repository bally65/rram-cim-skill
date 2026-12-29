#!/usr/bin/env bash
# Operate only in a work directory created by layout/generate.py.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "${1:?supply the build directory generated with --tt-def and --tech}"
test -s stage/shell/plan.json && test -s stage/shell/macro.gds
: "${MAGIC_TECH:?absolute path of local sky130A.tech}"
: "${TT_LIB:?path of the typical SKY130 HD liberty library}"
test -f "$TT_LIB" && test -f "$MAGIC_TECH"
export DESIGN=shell DENSITY=${DENSITY:-.69} PERIOD=${PERIOD:-32.0}
n=stage/shell
if [ -e "$n/routed.odb" ];then echo "Use a fresh build directory" >&2;exit 2;fi
cp "$TT_LIB" sky.lib
cp "$ROOT/flow/constraints.sdc" constraints.sdc
cp "$ROOT/rtl/controller.sv" controller.sv
if [ "${PROFILE:-base}" = compact ]; then
  sed 's/^module rwctrl_compact /module rwctrl /' "$ROOT/rtl/compact_controller.sv" >controller.sv
fi
"${YOSYS:-yowasp-yosys}" -p "read_verilog -lib $n/black.v; read_verilog -sv controller.sv $n/top.sv; synth -top tt_um_bitlm -flatten -noabc; dfflibmap -liberty sky.lib; abc -liberty sky.lib -dont_use sky130_fd_sc_hd__lpflow*; clean; stat -liberty sky.lib; hilomap -hicell sky130_fd_sc_hd__conb_1 HI -locell sky130_fd_sc_hd__conb_1 LO; splitnets; clean; write_verilog -noattr -noexpr -nohex -nodec $n/net.v" >"$n/synth.log" 2>&1
openroad -no_init -no_splash -threads "${THREADS:-2}" -exit "$ROOT/flow/route3.tcl" >"$n/route.log" 2>&1
test -e "$n/violations.rpt"
if [ -s "$n/violations.rpt" ];then echo "Unresolved routes in $n/violations.rpt" >&2;exit 1;fi
openroad -no_init -no_splash -threads 2 -exit "$ROOT/flow/fill.tcl" >"$n/fill.log" 2>&1
python3 "$ROOT/layout/taps.py" "$n"
python3 "$ROOT/layout/finish.py" "$n"
