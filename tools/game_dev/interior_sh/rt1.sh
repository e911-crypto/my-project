# rt1.sh — импорт новых файлов и запуск игры без графики (код городка: двери, душевые, коридоры)
. @S@/env.sh; export XDG_DATA_HOME=$S/int48/xdg; cd $S/int48/game
( . $S/int48/lk.sh; nice timeout 1500 $S/godot48/Godot_v4.8-stable_linux.x86_64 --headless --path . --import > $S/int48/log/imp_rt1.txt 2>&1; echo "rc импорта $? $(date +%T)" >> $S/int48/log/rt1.txt )
bash $S/int48/g.sh rt1 900 --shot=none >> $S/int48/log/rt1.txt 2>&1; echo КОНЕЦ >> $S/int48/log/rt1.txt
