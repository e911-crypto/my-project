#!/bin/bash
# рама b15 (бобышки головы 25 мм) + втулки, ограждения, бачок, лестница, щит решётки -> show_v14
cd /home/user/my-project; X=$R/tx
PART=M3110-028001,C0110-019006,C0120-009001 RENAME=frame_v3=frame_weldment python3 tools/hd785_dev/show/swap_units.py $R/show/show_v14.blend $R/show/show_v13.blend \
 $R/frame_b15/frame_v3b.blend:chassis $X/pm/bush.blend:chassis $X/fx/gd.blend:guards $X/fx/rs.blend:cooling $X/fx/st.blend:stairway $X/fx/cw.blend:cowl > $X/fx/t14.log 2>&1; echo "код $?"
