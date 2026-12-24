#!/bin/bash
cd /home/user/my-project
ALL="blk,body,body_exhaust,cab,cab_int,cab_step,cooling,cowl,deck,deck_rails,exhaust,exterior,front_brakes_L,front_brakes_R,front_support,greasepump,guards,hyd_accum,hyd_crossover,hyd_demand,hyd_sh_filter,hyd_suction,power_shafts,power_tx,pto_pump_bc,pto_pump_sh,pto_pump_tc,rear_panel,stairway,wheels"
export BLEND=$R/show/show_v17.blend DEPTH=0.7 TOP=600
A='chassis/^frame_weldment|@J3100-118001' B=$ALL flock $R/heavy.lock python3 tools/blender/qa/overlap.py > $R/show/v17_fr.txt 2>&1
A=cowl,cooling,guards B=$ALL,chassis flock $R/heavy.lock python3 tools/blender/qa/overlap.py > $R/show/v17_un.txt 2>&1
flock $R/heavy.lock python3 tools/hd785_catalog/registry.py $S/cat/zdata.json $R/show/reg17.json $R/show/reg17.md $R/show/show_v17.blend > $R/show/reg17.log 2>&1
echo "код $?"
