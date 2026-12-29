set n stage/$::env(DESIGN)
read_db $n/routed.odb
filler_placement {sky130_fd_sc_hd__fill_8 sky130_fd_sc_hd__fill_4 sky130_fd_sc_hd__fill_2 sky130_fd_sc_hd__fill_1}
global_connect
check_placement -verbose
write_def $n/fill.def
exit
