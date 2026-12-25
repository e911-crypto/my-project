# imp.sh — импорт новых моделей и атласов в копии rmu48/game (без графики), под общей блокировкой
. @S@/env.sh; L=$S/rmu48/log/imp.txt; echo "ждёт" > $L; . $S/rmu48/lk.sh; export XDG_DATA_HOME=$S/rmu48/xdg; mkdir -p $XDG_DATA_HOME; cd $S/rmu48/game
nice timeout 1500 $S/godot48/Godot_v4.8-stable_linux.x86_64 --headless --path . --import > $L 2>&1; echo "rc $? $(date +%T)" >> $L
