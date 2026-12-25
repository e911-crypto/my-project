# расчёт света АБК по частям (аргументы — части); при ошибке очередь останавливается
. @S@/env.sh; L=$S/int48/log/q3.txt; : > $L
for p in "$@"; do bash $S/int48/bk.sh rm_abk_$p $S/int48/room/abk $S/int48/room/a$p; r=$?; echo "расчёт $p rc $r $(date +%T)" >> $L; [ $r = 0 ] || break; done
echo КОНЕЦ >> $L
