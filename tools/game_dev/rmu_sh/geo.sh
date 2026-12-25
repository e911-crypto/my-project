# geo.sh <имя модуля без rm_> [ключи]: только геометрия и раскладка (без света), затем проверка
. @S@/env.sh; n=$1; shift; export PYTHONPATH=$S/rmu48/tools:$S/int48/tools:$PYTHONPATH; cd $S/rmu48/tools; o=$S/rmu48/room/$n; mkdir -p $o
nice -n 5 python3 $S/rmu48/tools/rm_bake.py rm_$n $S/ph/src $S/rmu48/room/${SGD:-signs}/signs.json $o --res 2048 --tex 56 --vert 40 --stage geo "$@" > $S/rmu48/log/geo_$n.txt 2>&1; echo "rc $?" >> $S/rmu48/log/geo_$n.txt
