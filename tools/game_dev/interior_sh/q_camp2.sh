# q_camp2.sh bake|pack <имя…> — городок: расчёт света и упаковка двумя очередями (каждая под heavy.lock, пороги по измеренным пикам)
. @S@/env.sh; L=$S/int48/log/q_$1.txt; : > $L; mode=$1; shift
for n in "$@"; do o=$S/int48/room/f_$n; mkdir -p $o; B=$S/int48/log/bake_$n.txt
 if [ $mode = bake ]; then r=1024; N=1000; case $n in camp_wing|camp_bar) r=2048;; esac; case $n in camp_*) N=2000;; esac
  ( NEED=$N; . $S/int48/lk.sh; cd $S/int48/tools; python3 -I $S/int48/pm.py расчёт_$n nice -n 10 python3 rm_bake.py rm_room_$n $S/ph/src $S/int48/room/camp2/signs.json $o --res $r --tex 56 --vert 40 --stage all > $B 2>&1 ); echo $? > $o/rc; echo "расчёт $n rc $(cat $o/rc) $(date +%T)" >> $L
 else until [ -s $o/rc ]; do sleep 10; done; [ $(cat $o/rc) = 0 ] || { echo "расчёт $n не удался — упаковки нет" >> $L; continue; }
  bash $S/int48/pk.sh room_$n $o; echo "упаковка $n: $(grep '^rc' $S/int48/log/pk_room_$n.txt | tr '\n' ' ') $(date +%T)" >> $L; fi
done; echo КОНЕЦ >> $L
