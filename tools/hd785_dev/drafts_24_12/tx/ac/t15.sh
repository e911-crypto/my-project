#!/bin/bash
# рама b16 + втулки + аккумуляторы тормозов -> show_v15
cd /home/user/my-project; X=$R/tx
RENAME=frame_v3=frame_weldment python3 tools/hd785_dev/show/swap_units.py $R/show/show_v15.blend $R/show/show_v14.blend \
 $R/frame_b16/frame_v3.blend:chassis $X/pm/bush.blend:chassis $X/ac/ac1.blend:hyd_accum > $X/ac/t15.log 2>&1; echo "код $?"
