# cc.sh — проверка кода городка и запуск игры после правки створок
. @S@/env.sh; export XDG_DATA_HOME=$S/int48/xdg; L=$S/int48/log/cc.txt; : > $L
( . $S/int48/lk.sh; cd $S/int48/game; nice -n 10 timeout 600 $S/godot48/Godot_v4.8-stable_linux.x86_64 --headless --path . -s scripts/dev/camp_check.gd > $S/int48/log/camp_check.txt 2>&1; echo "проверка городка rc $? $(date +%T)" >> $L )
bash $S/int48/g.sh rt2 900 --shot=none > $S/int48/log/rt2.txt 2>&1; echo "запуск игры: $(tail -1 $S/int48/log/rt2.txt) $(date +%T)" >> $L; echo КОНЕЦ >> $L
