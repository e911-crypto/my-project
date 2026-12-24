#!/bin/bash
cd /home/user/my-project
ALL="blk,body,body_exhaust,cab,cab_int,cab_step,cooling,cowl,deck,deck_rails,exhaust,exterior,front_brakes_L,front_brakes_R,front_support,greasepump,guards,hyd_demand,hyd_sh_filter,hyd_suction,power_shafts,power_tx,pto_pump_bc,pto_pump_sh,pto_pump_tc,rear_panel,stairway,wheels"
export BLEND=$R/show/show_v16.blend DEPTH=0.4 TOP=400
A=hyd_accum,hyd_crossover B=$ALL,chassis python3 tools/blender/qa/overlap.py > $R/show/v16_hyd.txt 2>&1
A='chassis/^frame_weldment|@H3410-03600[13]|frame_steer_cross|@J3100-118001' B=$ALL python3 tools/blender/qa/overlap.py > $R/show/v16_fr.txt 2>&1
echo "код $?"
