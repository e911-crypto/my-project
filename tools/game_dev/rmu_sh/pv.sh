# pv.sh <модуль> <имя> x0 x1 z0 z1 [наклон] [поворот]
. @S@/env.sh; p=$1; n=$2; shift 2; export PYTHONPATH=$S/rmu48/tools:$S/int48/tools:$PYTHONPATH; cd $S/rmu48/tools
timeout 900 nice -n 6 python3 $S/rmu48/tools/preview.py $S/rmu48/room/$p/geo.pkl $S/rmu48/room/${SGD:-signs}/signs.png $S/rmu48/vw/p_$n.png "$@" > $S/rmu48/log/pv_$n.txt 2>&1; echo "rc $?" >> $S/rmu48/log/pv_$n.txt
