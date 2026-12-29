#!/usr/bin/env bash
# Operate only in a work directory created by layout/generate.py.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "${1:?supply the build directory generated with --tt-def and --tech}"
test -s stage/shell/plan.json && test -s stage/shell/macro.gds
: "${MAGIC_TECH:?absolute path of local sky130A.tech}"
: "${TT_LIB:?path of the typical SKY130 HD liberty library}"
test -f "$TT_LIB" && test -f "$MAGIC_TECH"
export DESIGN=shell PERIOD=${PERIOD:-32.0}
n=stage/shell
if [ -e "$n/routed.odb" ];then echo "Use a fresh build directory" >&2;exit 2;fi
cp "$TT_LIB" sky.lib
cp "$ROOT/flow/constraints.sdc" constraints.sdc
config=base
if [ -f "$n/profile" ]; then config=$(cat "$n/profile"); fi
export GUARD=18 EDGE_CLEARANCE=0
flow=route3.tcl
case "$config" in
  base)
    density=.69
    ctrl=controller.sv
    case "${PROFILE:-base}" in
      base) cp "$ROOT/rtl/controller.sv" "$ctrl" ;;
      compact) sed 's/^module rwctrl_compact /module rwctrl /' "$ROOT/rtl/compact_controller.sv" >"$ctrl" ;;
      *) echo "Use --tree or --guarded when generating the shell" >&2; exit 2 ;;
    esac ;;
  guarded4|tree4|tree5|tree6|single6|single7|single8)
    mkdir -p rtl
    cp "$ROOT/flow/cadence.sdc" cadence.sdc
    flow=tree.tcl
    case "$config" in
      single6|single7|single8)
        case "$config" in
          single6) density=.73; export GUARD=25; ctrl=rtl/fold.sv ;;
          single7) density=.81; export GUARD=10; ctrl=rtl/high7.sv ;;
          single8)
            density=.90
            ctrl=rtl/high8.sv
            flow=single8.tcl
            export EIGHT_DRIVE=${EIGHT_DRIVE:-balanced}
            case "$EIGHT_DRIVE" in
              reference|sized|buffered|fanout|extended|balanced) ;;
              *) echo "Unknown EIGHT_DRIVE profile" >&2; exit 2 ;;
            esac ;;
        esac
        sed "s/^module rwctrl_${config} /module rwctrl /" "$ROOT/rtl/$config.sv" >"$ctrl" ;;
      guarded4)
        density=.68
        export GUARD=20 EDGE_CLEARANCE=1
        ctrl=rtl/m151.sv
        sed 's/^module rwctrl_compact /module rwctrl /' "$ROOT/rtl/compact_controller.sv" >"$ctrl" ;;
      tree4|tree5|tree6)
        case "$config" in
          tree4) density=.74 ;;
          tree5) density=.72 ;;
          tree6) density=.78;export GUARD=8 ;;
        esac
        ctrl=rtl/tree.sv
        sed 's/^module rwctrl_tree /module rwctrl /' "$ROOT/rtl/tree_controller.sv" >"$ctrl" ;;
    esac ;;
  *) echo "Unknown generated profile" >&2; exit 2 ;;
esac
export DENSITY=${DENSITY:-$density}
"${YOSYS:-yowasp-yosys}" -p "read_verilog -lib $n/black.v; read_verilog -sv $ctrl $n/top.sv; synth -top tt_um_bitlm -flatten -noabc; dfflibmap -liberty sky.lib; abc -liberty sky.lib -dont_use sky130_fd_sc_hd__lpflow*; clean; stat -liberty sky.lib; hilomap -hicell sky130_fd_sc_hd__conb_1 HI -locell sky130_fd_sc_hd__conb_1 LO; splitnets; clean; write_verilog -noattr -noexpr -nohex -nodec $n/net.v" >"$n/synth.log" 2>&1
openroad -no_init -no_splash -threads "${THREADS:-2}" -exit "$ROOT/flow/$flow" >"$n/route.log" 2>&1
test -e "$n/violations.rpt"
if [ -s "$n/violations.rpt" ];then echo "Unresolved routes in $n/violations.rpt" >&2;exit 1;fi
openroad -no_init -no_splash -threads 2 -exit "$ROOT/flow/fill.tcl" >"$n/fill.log" 2>&1
python3 "$ROOT/layout/taps.py" "$n"
python3 "$ROOT/layout/finish.py" "$n"
if grep -q '(VIOLATED)' "$n/route.log";then
  echo "Electrical limits were flagged. Consult the final sections of stage/shell/route.log" >&2
fi
