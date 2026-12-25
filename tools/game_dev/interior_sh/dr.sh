# dr.sh <здание> <первая> <последняя> — двери по одной створке, без графики
. @S@/env.sh; export XDG_DATA_HOME=$S/int48/xdg; L=$S/int48/log/dr_$1.txt; : > $L; . $S/int48/lk.sh; cd $S/int48/game
for i in $(seq $2 $3); do nice -n 10 timeout 170 $S/godot48/Godot_v4.8-stable_linux.x86_64 --headless --path . -s scripts/dev/door_one.gd -- $1 $i > $S/int48/log/dr_one.txt 2>&1; echo "створка $i rc $? $(date +%T)" >> $L; grep -a "ДВЕРЬ\|ДВЕРИ всего\|SCRIPT ERROR\|МАЛЫЙ" -A1 $S/int48/log/dr_one.txt | cut -c1-400 >> $L; done; echo КОНЕЦ >> $L
