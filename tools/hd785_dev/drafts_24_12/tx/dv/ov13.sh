cd /home/user/my-project
C=$(python3 - <<'P'
import bpy,os
with bpy.data.libraries.load(os.environ["BLEND"]) as (a,b): print("COLS="+",".join(c for c in a.collections if c not in ("hyd_sh_filter","hyd_suction","hyd_demand","pto_pump_sh","Collection","Scene Collection")))
P
)
C=$(echo "$C" | grep -a "^COLS=" | cut -c6-)
A=hyd_sh_filter,hyd_suction,hyd_demand,pto_pump_sh B="$C" python3 tools/blender/qa/overlap.py > $R/tx/dv/v13_hyd.txt 2>&1
A=hyd_sh_filter,hyd_suction B="hyd_demand,pto_pump_sh" python3 tools/blender/qa/overlap.py > $R/tx/dv/v13_hyd2.txt 2>&1
