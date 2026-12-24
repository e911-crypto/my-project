#!/bin/bash
# Двигатель eng_z (новые exh, exhsens) и выпуск J3510 → show_v11; затем касания двигателя и выпуска с машиной.
cd /home/user/my-project
export OUT=$R/show/show_v11.blend
flock $R/heavy.lock python3 tools/hd785_dev/show/replace_engine.py $R/show/show_v10c.blend $R/sim/st/eng_z.blend > $R/n10/t1.log 2>&1; echo "двигатель код $?"; grep -a "^REMOVED\|^ENGINE\|ПРОВЕРКА\|^SAVED\|Error\|не сохраняю" $R/n10/t1.log | cut -c1-160
unset OUT
flock $R/heavy.lock python3 tools/hd785_dev/show/swap_units.py $R/show/show_v11.blend $R/show/show_v11.blend $R/ex/p/exhaust_probe.blend:exhaust > $R/n10/t2.log 2>&1; echo "выпуск код $?"; tail -n 6 $R/n10/t2.log | cut -c1-200
