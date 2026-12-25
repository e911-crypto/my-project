# q7.sh — прогон --shot=none после правки, затем свет 1e, 2w, 2e с упаковкой, установка АБК
. @S@/env.sh; L=$S/int48/log/q5.txt; : > $L; export XDG_DATA_HOME=$S/int48/xdg
pk() { bash $S/int48/pk.sh abk_$1 $S/int48/room/a$1; echo "упаковка $1: $(grep '^rc' $S/int48/log/pk_abk_$1.txt | tr '\n' ' ') $(date +%T)" >> $L; }
bash $S/int48/g.sh rt1 900 --shot=none > $S/int48/log/rt1.txt 2>&1; echo "запуск игры: $(tail -1 $S/int48/log/rt1.txt) $(date +%T)" >> $L
for p in 1e 2w 2e; do bash $S/int48/bk.sh rm_abk_$p $S/int48/room/abk $S/int48/room/a$p; r=$?; echo "расчёт $p rc $r $(date +%T)" >> $L; [ $r = 0 ] && pk $p; done
echo КОНЕЦ >> $L
