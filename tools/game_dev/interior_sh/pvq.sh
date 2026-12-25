# обзор частей АБК: половина этажа (север/юг) × две вырезки в родном размере (304 т/м)
. @S@/env.sh; L=$S/int48/log/pvq.txt; : > $L
while read p n x0 x1 z0 z1; do
 for c in "l 0,0.5,0,1" "r 0.5,1,0,1"; do set -- $c
  ( . $S/int48/lk.sh; cd $S/int48/tools; timeout 900 nice -n 6 python3 preview.py $S/int48/room/a$p/geo.pkl $S/int48/vw/signs_half.png $S/int48/vw/q_${p}_$n$1.png $x0 $x1 $z0 $z1 24 0 $2 > $S/int48/log/pv_q.txt 2>&1; echo "$p $n$1 rc $? $(date +%T)" >> $L )
 done
done <<E2
1w s -14.9 -2.5 0.3 5.9
1w n -14.9 -2.5 -5.9 -0.3
1e s 2.5 14.9 0.3 5.9
1e n 2.5 14.9 -5.9 -0.3
2w s -14.9 -2.5 0.3 5.9
2w n -14.9 -2.5 -5.9 -0.3
2e s 2.5 14.9 0.3 5.9
2e n 2.5 14.9 -5.9 -0.3
E2
echo КОНЕЦ >> $L
