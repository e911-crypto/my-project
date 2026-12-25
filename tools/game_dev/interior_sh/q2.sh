# диспетчерская: двери по одной створке, затем запуск мира без графики
. @S@/env.sh; L=$S/int48/log/q2.txt; : > $L; export XDG_DATA_HOME=$S/int48/xdg; GD=$S/godot48/Godot_v4.8-stable_linux.x86_64
( . $S/int48/lk.sh; cd $S/int48/game
for i in 0 1 2 3 4; do nice timeout 170 $GD --headless --path . -s scripts/dev/door_one.gd -- dispatch $i > $S/int48/log/door_dispatch_$i.txt 2>&1; echo "створка $i rc $? $(date +%T)" >> $L; done )
( . $S/int48/lk.sh; cd $S/int48/game; nice timeout 600 $GD --headless --path . -- --newgame --shot=none > $S/int48/log/shotnone.txt 2>&1; echo "запуск мира rc $? $(date +%T)" >> $L )
echo КОНЕЦ >> $L
