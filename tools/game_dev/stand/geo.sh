#!/bin/bash
# geo.sh <модуль без rm_> <папка атласа> — геометрия с проводкой и проверка пересечений
S=/tmp/claude-0/s/718508550657/scratchpad; . $S/env.sh >/dev/null; cd /home/user/my-project/tools/interiors; o=$S/m48/abk/out/$1; mkdir -p $o
nice -n 10 python3 rm_bake.py rm_$1 $S/m48/ph_all $S/m48/$2/sg/signs.json $o --res 2048 --tex 56 --vert 40 --stage geo --fast > $o/geo.txt 2>&1; tail -3 $o/geo.txt
nice -n 10 python3 rm_check.py rm_$1 $o/geo.pkl none > $o/chk.txt 2>&1; wc -l $o/chk.txt
