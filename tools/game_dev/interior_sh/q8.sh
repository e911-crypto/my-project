# q8.sh — 1) досчитать 1e и упаковать; 2) проверки camp1 в движке; 3) свет 2w, 2e; 4) установка АБК; 5) свет городка
. @S@/env.sh; L=$S/int48/log/q5.txt; export XDG_DATA_HOME=$S/int48/xdg; GD=$S/godot48/Godot_v4.8-stable_linux.x86_64
pk() { bash $S/int48/pk.sh abk_$1 $S/int48/room/a$1; echo "упаковка $1: $(grep '^rc' $S/int48/log/pk_abk_$1.txt | tr '\n' ' ') $(date +%T)" >> $L; }
until grep -q "^rc" $S/int48/log/bake_rm_abk_1e.txt; do sleep 10; done; echo "расчёт 1e $(tail -1 $S/int48/log/bake_rm_abk_1e.txt) $(date +%T)" >> $L; grep -q "^rc 0" $S/int48/log/bake_rm_abk_1e.txt && pk 1e
until ! pgrep -f "mini_trv" > /dev/null; do sleep 10; done
( . $S/int48/lk.sh; cd $S/int48/game; python3 -I $S/int48/pm.py импорт2 nice -n 10 timeout 1500 $GD --headless --path . --import > $S/int48/log/imp_rt2.txt 2>&1; echo "rc импорта $? $(date +%T)" >> $L )
( . $S/int48/lk.sh; cd $S/int48/game; python3 -I $S/int48/pm.py городок nice -n 10 timeout 600 $GD --headless --path . -s scripts/dev/camp_check.gd > $S/int48/log/camp_check.txt 2>&1; echo "проверка городка rc $? $(date +%T)" >> $L )
bash $S/int48/g.sh rt2 900 --shot=none > $S/int48/log/rt2.txt 2>&1; echo "запуск игры: $(tail -1 $S/int48/log/rt2.txt) $(date +%T)" >> $L
for b in "room_living 0" "room_laundry 0" "room_wc_m 3" "room_wc_f 4" "room_shower_m 3" "room_shower_f 3"; do set -- $b; bash $S/int48/dr.sh $1 0 $2 > /dev/null 2>&1; echo "двери $1: $(grep -c 'ничего не задевают 1' $S/int48/log/dr_$1.txt) из $(($2+1)) $(date +%T)" >> $L; done; echo "ПРОВЕРКИ ГОРОДКА КОНЕЦ" >> $L
for p in 2w 2e; do bash $S/int48/bk.sh rm_abk_$p $S/int48/room/abk $S/int48/room/a$p; r=$?; echo "расчёт $p rc $r $(date +%T)" >> $L; [ $r = 0 ] && pk $p; done
echo "АБК КОНЕЦ" >> $L
