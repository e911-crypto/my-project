#!/bin/bash
# рама №19 + втулки + облицовка + радиатор + бачок + щитки со стойкой капота + платформа 8A140 -> show_v17
cd /home/user/my-project; X=$R/tx
export PART=J3630-009002,C0110-019006,C0120-009001,L3100-086001 RENAME=frame_v3=frame_weldment DROPALL='@(01010-81020|01643-31032)@C0120-009001'
flock $R/heavy.lock python3 tools/hd785_dev/show/swap_units.py $R/show/show_v17.blend $R/show/show_v16.blend \
 $R/frame_b19/frame_v3.blend:chassis $X/xo/ste.blend:chassis $X/fx/cwo.blend:cowl $X/fx/rad.blend:cooling $X/fx/rs.blend:cooling $X/fx/gd.blend:guards $X/fx/pl.blend:deck > $X/xo/t17.log 2>&1; echo "код $?"
