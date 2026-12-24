#!/bin/bash
# Одна установка: рама b13 + втулки, бак, фильтры ВД, всасывание, поддон, насос sh, клапан рулевого -> show_v13
cd /home/user/my-project; X=$R/tx
WHOLE=hyd_sh_filter,hyd_suction,hyd_demand,pto_pump_sh RENAME=frame_v3=frame_weldment python3 tools/hd785_dev/show/swap_units.py $R/show/show_v13.blend $R/show/show_v12.blend \
 $R/frame_b13/frame_v3.blend:chassis $X/pm/bush.blend:chassis $X/dv/p13.blend $X/dv/shf1.blend:hyd_sh_filter $X/su/su.blend:hyd_suction $X/pm/pm_sh.blend:pto_pump_sh $X/dv/dv.blend:hyd_demand > $X/dv/t13.log 2>&1; echo "код $?"
