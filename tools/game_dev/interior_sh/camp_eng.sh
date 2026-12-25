# camp_eng.sh <метка> <здание:последняя створка…> — двери с мебелью (≈0,4 ГБ), затем импорт и запуск игры (ждут памяти)
. @S@/env.sh; export XDG_DATA_HOME=$S/int48/xdg; t=$1; shift; L=$S/int48/log/eng_$t.txt; : > $L; GD=$S/godot48/Godot_v4.8-stable_linux.x86_64
for b in "$@"; do n=${b%:*}; m=${b#*:}; NEED=400 bash $S/int48/dr.sh $n 0 $m > /dev/null 2>&1; echo "двери $n: $(grep -c 'ничего не задевают 1' $S/int48/log/dr_$n.txt) из $((m+1)) $(date +%T)" >> $L; done; echo "ДВЕРИ КОНЕЦ" >> $L
[ -n "$ONLYDOORS" ] && exit
( NEED=1500; . $S/int48/lk.sh; cd $S/int48/game; nice -n 10 timeout 1500 $GD --headless --path . --import > $S/int48/log/imp_$t.txt 2>&1; echo "rc импорта $? $(date +%T)" >> $L )
bash $S/int48/g.sh $t 900 --shot=none > $S/int48/log/out_$t.txt 2>&1; echo "запуск игры: $(tail -1 $S/int48/log/out_$t.txt), ошибок скриптов $(grep -a -c 'SCRIPT ERROR\|Parse Error' $S/int48/log/g_$t.txt) $(date +%T)" >> $L; echo КОНЕЦ >> $L
