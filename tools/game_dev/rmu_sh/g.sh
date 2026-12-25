# g.sh <имя> <секунды> [ключи] — игра 4.8 без графики в копии rmu48, под общей блокировкой
. @S@/env.sh; n=$1; t=$2; shift 2; mkdir -p $S/rmu48/xdg; export XDG_DATA_HOME=$S/rmu48/xdg; cd $S/rmu48/game; L=$S/rmu48/log/g_$n.txt; echo "ждёт" > $L
. $S/rmu48/lk.sh
nice timeout $t $S/godot48/Godot_v4.8-stable_linux.x86_64 --headless --path . "$@" > $L 2>&1; echo "rc $?" >> $L
sed -i 's/\x1b\[[0-9;]*m//g' $L; grep -a "SCRIPT ERROR\|Parse\|USER ERROR\|ERROR:" -A2 $L | grep -v "^--" | sort | uniq -c | sort -rn | head -20 | cut -c1-230 > $S/rmu48/log/g_$n.err; tail -1 $L >> $S/rmu48/log/g_$n.err
