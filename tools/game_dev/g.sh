# g.sh <имя> <секунды> [ключи] — игра 4.8 без графики
. @S@/env.sh; n=$1; t=$2; shift 2; export XDG_DATA_HOME=$S/m48/xdg; cd $S/m48/game
timeout $t $S/godot48/Godot_v4.8-stable_linux.x86_64 --headless --path . -- --newgame "$@" > $S/m48/log/g_$n.txt 2>&1; echo "rc $?" >> $S/m48/log/g_$n.txt
sed 's/\x1b\[[0-9;]*m//g' $S/m48/log/g_$n.txt | grep -a "SCRIPT ERROR\|Parse\|USER ERROR" -A2 | grep -v "^--" | sort | uniq -c | sort -rn | head -${L:-24} | cut -c1-230; sed 's/\x1b\[[0-9;]*m//g' $S/m48/log/g_$n.txt | grep -a "лучи"; tail -1 $S/m48/log/g_$n.txt
