#!/bin/bash
# Одна установка: двигатель eng_ad, рама b12, опоры двигателя, наддув, ГТР + КПП, насосы, валы -> show_v12
cd /home/user/my-project; X=$R/tx/pm
OUT=$R/show/show_v12.blend python3 tools/hd785_dev/show/replace_engine.py $R/show/show_v11.blend $R/sim/st/eng_ad.blend > $X/t1.log 2>&1; echo "двигатель код $?"; grep -a "^REMOVED\|^ENGINE\|ПРОВЕРКА\|^SAVED\|Error\|не сохраняю" $X/t1.log | cut -c1-160
[ -f $R/show/show_v12.blend ] || exit 1
WHOLE=power_tx,power_shafts,pto_pump_sh,pto_pump_bc,pto_pump_tc RENAME=frame_v3=frame_weldment python3 tools/hd785_dev/show/swap_units.py $R/show/show_v12.blend $R/show/show_v12.blend $R/frame_b12/frame_v3.blend:chassis $X/mnt.blend:chassis $X/ca.blend:cooling $X/ptx.blend:power_tx $X/pm_sh.blend:pto_pump_sh $X/pm_bc.blend:pto_pump_bc $X/pm_tc.blend:pto_pump_tc $R/tx/sf/sf.blend:power_shafts > $X/t2.log 2>&1; echo "узлы код $?"; tail -n 45 $X/t2.log | cut -c1-190
