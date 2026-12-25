# vw.sh <модуль> <имя> x y z tx ty tz [fov] [Ш В]
. @S@/env.sh; p=$1; n=$2; shift 2; export PYTHONPATH=$S/rmu48/tools:$S/int48/tools:$PYTHONPATH; cd $S/rmu48/tools
. $S/rmu48/lk.sh
timeout 900 nice -n 6 python3 view.py $S/rmu48/room/$p/geo.pkl $S/rmu48/room/${SGD:-signs}/signs.png $S/rmu48/vw/v_$n.png "$@" > $S/rmu48/log/vw_$n.txt 2>&1; echo "rc $?" >> $S/rmu48/log/vw_$n.txt
