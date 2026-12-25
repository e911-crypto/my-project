# очередь: диспетчерская — упаковка, сборка сцены, импорт, проверка сцены
. @S@/env.sh; L=$S/int48/log/q1.txt; : > $L
bash $S/int48/pk.sh dispatch $S/int48/room/d2 >> $L 2>&1; echo "pk rc $? $(date +%T)" >> $L
( . $S/int48/lk.sh; cd $S/int48/game; nice timeout 1500 $S/godot48/Godot_v4.8-stable_linux.x86_64 --headless --path . --import > $S/int48/log/import_q1.txt 2>&1; echo "импорт rc $? $(date +%T)" >> $L
nice timeout 300 $S/godot48/Godot_v4.8-stable_linux.x86_64 --headless --path . -s $S/int48/scn_check.gd -- dispatch > $S/int48/log/scn_dispatch.txt 2>&1; echo "сцена rc $? $(date +%T)" >> $L )
echo КОНЕЦ >> $L
