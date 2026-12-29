set n stage/$::env(DESIGN)
set period $::env(PERIOD)
set density $::env(DENSITY)
read_lef -tech -library tech/sky130_fd_sc_hd.tlef
read_lef -library tech/sky130_fd_sc_hd_merged.lef
read_liberty tech/ss_n40C_1v60.lib
read_lef -library $n/macro.lef
read_liberty $n/macro.lib
read_verilog $n/net.v
link_design tt_um_bitlm
read_def -floorplan_initialize $n/tile.def
source $n/loc.tcl
source cadence.sdc
source tech/setRC.tcl
set_dont_use {sky130_fd_sc_hd__lpflow* sky130_fd_sc_hd__probe*}
add_global_connection -net VPWR -inst_pattern {.*} -pin_pattern {^VPWR$} -power
add_global_connection -net VPWR -inst_pattern {.*} -pin_pattern {^VPB$}
add_global_connection -net VGND -inst_pattern {.*} -pin_pattern {^VGND$} -ground
add_global_connection -net VGND -inst_pattern {.*} -pin_pattern {^VNB$}
global_connect
set_voltage_domain -name CORE -power VPWR -ground VGND
define_pdn_grid -name grid -voltage_domains CORE -pins {met4}
add_pdn_stripe -grid grid -layer met1 -width 0.48 -pitch 5.44 -offset 0 -followpins
add_pdn_stripe -grid grid -layer met4 -width 1.60 -pitch 104.88 -offset 14.01 -spacing 18.64
add_pdn_connect -grid grid -layers {met1 met4}
define_pdn_grid -name memory -macro -default -starts_with POWER -halo {0 0}
add_pdn_connect -grid memory -layers {met3 met4}
pdngen

set_routing_layers -signal met1-met4 -clock met3-met4
set_global_routing_layer_adjustment met1-met4 0.00
set_placement_padding -global -left 0 -right 0
write_def $n/init.def
global_placement -density $density -routability_driven
estimate_parasitics -placement
repair_design -max_wire_length 720 -cap_margin 0 -slew_margin 0
detailed_placement
clock_tree_synthesis -buf_list {sky130_fd_sc_hd__clkbuf_2 sky130_fd_sc_hd__clkbuf_4 sky130_fd_sc_hd__clkbuf_8} -root_buf sky130_fd_sc_hd__clkbuf_4 -sink_clustering_enable
set_propagated_clock [all_clocks]
detailed_placement
estimate_parasitics -placement
repair_timing -setup
repair_timing -hold -hold_margin 0.015
detailed_placement
global_connect
check_placement -verbose
# Yosys may leave an unused literal named zero_; assert no terminal is attached.
set empty_net [[ord::get_db_block] findNet zero_]
if {$empty_net != "NULL"} {
 if {[llength [$empty_net getITerms]] != 0 || [llength [$empty_net getBTerms]] != 0} {error "not an empty net"}
 odb::dbNet_destroy $empty_net
}
# Optional drive changes for the example's exact synthesis and placement build.
# Check cell identities before applying any strength or buffer changes.
proc checked_strength {instance old new} {
  set obj [[ord::get_db_block] findInst $instance]
  if {$obj == "NULL"} { error "Re-evaluate resizing for this gate netlist" }
  set current [[$obj getMaster] getName]
  if {$current != "sky130_fd_sc_hd__$old"} {error "Unexpected driver $instance ($current)"}
  replace_cell $instance sky130_fd_sc_hd__$new
}
set strength $::env(EIGHT_DRIVE)
if {$strength ne "reference"} {
  if {$strength eq "sized"} {
    checked_strength _0647_ nor4_2 nor4_4
  }
  checked_strength _0922_ nor3_2 nor3_4
  checked_strength _1016_ nor2_1 nor2_2
  checked_strength _0917_ o21ai_2 o21ai_4
  checked_strength _1021_ o21ai_0 o21ai_1
  checked_strength _0702_ nor4_1 nor4_2
  checked_strength _0575_ o31ai_1 o31ai_2
  checked_strength _0560_ nor2_1 nor2_2
  checked_strength _0883_ a221oi_1 a221oi_2
  if {$strength eq "fanout" || $strength eq "extended" || $strength eq "balanced"} {
    checked_strength _0756_ nor2_2 nor2_4
    checked_strength _0593_ nand4_1 nand4_2
  }
  if {$strength eq "extended" || $strength eq "balanced"} {
    checked_strength _0540_ o31ai_1 o31ai_2
  }
  if {$strength eq "balanced"} {
    checked_strength _1089_ dfxtp_1 dfxtp_2
    checked_strength _0971_ nor2_1 nor2_2
  }
  if {$strength eq "buffered" || $strength eq "fanout" || $strength eq "extended" || $strength eq "balanced"} {
    if {[llength [get_pins _0647_/Y]] != 1} {error "Missing source pin"}
    set ncheck [get_name [get_nets -of_objects [get_pins _0647_/Y]]]
    if {$ncheck ne "_0224_"} {error "The cross-array connection changed"}
    insert_buffer -buffer_cell sky130_fd_sc_hd__buf_2 -net _0224_ -location {6.44 38.08} -buffer_name read_strength -net_name read_crossing
  }
  if {$strength eq "fanout" || $strength eq "extended" || $strength eq "balanced"} {
    insert_buffer -buffer_cell sky130_fd_sc_hd__buf_4 -net {ctl.feat[0]} -location {65.55 103.36} -buffer_name feature_drive -net_name feature_fanout
  }
  detailed_placement
  global_connect
  check_placement -verbose
  estimate_parasitics -placement
}
write_def $n/placed.def
# Global guides can be congested. Detailed-route and geometry errors still fail the build.
global_route -allow_congestion -congestion_iterations 70 -verbose
estimate_parasitics -global_routing
write_db $n/global.odb
report_clock_min_period -include_port_paths
report_worst_slack -max -digits 4
report_worst_slack -min -digits 4
report_design_area
detailed_route -via_in_pin_bottom_layer li1 -via_in_pin_top_layer li1 -via_access_layer li1 -output_drc $n/violations.rpt -droute_end_iter 50 -drc_report_iter_step 3
write_def $n/routed.def
write_verilog $n/routed.v
write_db $n/routed.odb
define_process_corner -ext_model_index 0 X
extract_parasitics -ext_model_file tech/rcx_patterns.rules
write_spef $n/chip.spef
write_cdl -masters [list tech/sky130hd.cdl $n/macro.cdl] $n/chip.cdl
read_spef $n/chip.spef
report_design_area
report_checks -path_delay max -fields {slew cap net fanout} -digits 4
report_checks -path_delay min -digits 4
report_clock_min_period -include_port_paths
report_worst_slack -max -digits 4
report_worst_slack -min -digits 4
report_check_types -max_slew -max_capacitance -violators
report_power
exit
