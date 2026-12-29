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
if {$::env(EDGE_CLEARANCE) == 1} {
  create_blockage -region {32.200 73.440 128.340 76.160}
}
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
write_def $n/placed.def
global_route -congestion_iterations 70 -verbose
estimate_parasitics -global_routing
global_route -start_incremental
repair_design -max_wire_length 800 -cap_margin $::env(GUARD) -slew_margin $::env(GUARD)
detailed_placement
global_connect
global_route -end_incremental -congestion_iterations 70 -verbose
estimate_parasitics -global_routing
report_check_types -max_capacitance -max_slew -violators
report_worst_slack -min -digits 4
check_placement -verbose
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
