#!/bin/bash
# рама b18 + лестница + щитки + облицовка + разобщительный клапан рулевого + цилиндры поворота + коробка рычага -> show_v16
cd /home/user/my-project; X=$R/tx
PART=J3630-009002,M3110-028001,C0110-019006,C0120-009001 RENAME=frame_v3=frame_weldment python3 tools/hd785_dev/show/swap_units.py $R/show/show_v16.blend $R/show/show_v15.blend \
 $R/frame_b18/frame_v3.blend:chassis $X/xo/ste.blend:chassis $X/xo/cro.blend:hyd_crossover $X/fx/gd.blend:guards $X/fx/st.blend:stairway $X/fx/cw.blend:cowl > $X/xo/t16.log 2>&1; echo "код $?"
