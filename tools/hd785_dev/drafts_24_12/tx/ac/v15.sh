cd /home/user/my-project
ALL=$(python3 - <<'P'
import re,os
s=open(os.environ["R"]+"/tx/fx/t14.log",errors="ignore").read()
print("blk,body,body_exhaust,cab,cab_int,cab_step,chassis,cooling,cowl,deck,deck_rails,exhaust,exterior,front_brakes_L,front_brakes_R,front_support,greasepump,guards,hyd_demand,hyd_sh_filter,hyd_suction,power_shafts,power_tx,pto_pump_bc,pto_pump_sh,pto_pump_tc,rear_panel,stairway,wheels")
P
)
BLEND=$R/show/show_v15.blend A=hyd_accum B=$ALL DEPTH=0.4 TOP=60 python3 tools/blender/qa/overlap.py > $R/show/v15_ac.txt 2>&1
B2=$(echo $ALL | sed 's/chassis,//')
BLEND=$R/show/show_v15.blend A=chassis/^frame_weldment B=$B2 DEPTH=0.4 TOP=400 python3 tools/blender/qa/overlap.py > $R/show/v15_fr.txt 2>&1
