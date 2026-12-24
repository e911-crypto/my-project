#!/bin/bash
cd /home/user/my-project
RX=2400 RY=1600 SPP=80 SKY=3.1 SUN=7.2 VIEWS=std_q_front,std_q_rear,std_left,std_right,std_front,std_rear,std_top,std_bottom flock $R/heavy.lock python3 tools/hd785_dev/show/photo_view.py $R/show/v17_view.blend $R/show/v17s/f > $R/show/v17s/f.log 2>&1; echo "код $?"; grep -a "DONE\|Error" $R/show/v17s/f.log | cut -c1-200
