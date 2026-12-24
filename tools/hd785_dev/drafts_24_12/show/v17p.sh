#!/bin/bash
cd /home/user/my-project
RX=640 RY=427 SPP=12 SKY=3.1 SUN=7.2 VIEWS=std_q_front flock $R/heavy.lock python3 tools/hd785_dev/show/photo_view.py $R/show/v17_view.blend $R/show/v17s/p_ > $R/show/v17s/p.log 2>&1; echo "код $?"; grep -a "DONE\|Error\|Peak\|Mem:" $R/show/v17s/p.log | tail -3 | cut -c1-200
