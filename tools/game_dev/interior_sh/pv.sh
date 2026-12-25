# pv.sh <часть> <имя> x0 x1 z0 z1 [наклон] [поворот]
. @S@/env.sh; p=$1; n=$2; shift 2; cd $S/int48/tools
timeout 900 nice -n 6 python3 preview.py $S/int48/room/a$p/geo.pkl $S/int48/room/abk/signs.png $S/int48/vw/p_$n.png "$@" > $S/int48/log/pv_$n.txt 2>&1; echo "rc $?" >> $S/int48/log/pv_$n.txt
