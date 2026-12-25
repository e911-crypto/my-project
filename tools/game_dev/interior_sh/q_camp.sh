# q_camp.sh <имя…> — городок: расчёт света, упаковка и сборка сцен по одной; ждёт конца расчёта АБК
. @S@/env.sh; L=$S/int48/log/q_camp.txt; : > $L
until grep -q "АБК КОНЕЦ" $S/int48/log/q5.txt; do sleep 20; done
one() { ( n=$1; r=$2; o=$S/int48/room/f_$n; mkdir -p $o; NEED=2000; . $S/int48/lk.sh; cd $S/int48/tools; python3 -I $S/int48/pm.py расчёт_$n nice -n 10 python3 rm_bake.py rm_room_$n $S/ph/src $S/int48/room/camp2/signs.json $o --res $r --tex 56 --vert 40 --stage all > $S/int48/log/bake_$n.txt 2>&1 ); }
for n in "$@"; do r=1024; case $n in camp_wing|camp_bar) r=2048;; esac
 one $n $r; c=$?; echo "расчёт $n rc $c $(date +%T)" >> $L; [ $c = 0 ] || continue
 bash $S/int48/pk.sh room_$n $S/int48/room/f_$n; echo "упаковка $n: $(grep '^rc' $S/int48/log/pk_room_$n.txt | tr '\n' ' ') $(date +%T)" >> $L
done
echo КОНЕЦ >> $L
