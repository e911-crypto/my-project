# g.sh <имя> <секунды> [ключи] — игра 4.8 без графики в копии int48
. @S@/env.sh; n=$1; t=$2; shift 2; export XDG_DATA_HOME=$S/int48/xdg; cd $S/int48/game
. $S/int48/lk.sh
python3 -I $S/int48/pm.py игра_$n nice -n 10 timeout $t $S/godot48/Godot_v4.8-stable_linux.x86_64 --headless --path . -- --newgame "$@" > $S/int48/log/g_$n.txt 2>&1; echo "rc $?" >> $S/int48/log/g_$n.txt
sed -i 's/\x1b\[[0-9;]*m//g' $S/int48/log/g_$n.txt; grep -a "SCRIPT ERROR\|Parse\|USER ERROR" -A2 $S/int48/log/g_$n.txt | grep -v "^--" | sort | uniq -c | sort -rn | head -${L:-16} | cut -c1-230; tail -1 $S/int48/log/g_$n.txt
