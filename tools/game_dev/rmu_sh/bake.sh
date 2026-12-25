# bake.sh <имя модуля без rm_> [ключи]: полный расчёт света под общей блокировкой, при free ≥ 4 ГБ
. @S@/env.sh; n=$1; shift; export PYTHONPATH=$S/rmu48/tools:$S/int48/tools:$PYTHONPATH; cd $S/rmu48/tools; o=$S/rmu48/room/$n; l=$S/rmu48/log/bake_$n.txt; echo "ждёт" > $l
. $S/rmu48/lk.sh; echo "начат $(date +%T)" >> $l; nice -n 8 python3 $S/rmu48/tools/rm_bake.py rm_$n $S/ph/src $S/rmu48/room/${SGD:-signs}/signs.json $o --res 2048 --tex 56 --vert 40 --stage bake "$@" >> $l 2>&1; echo "rc $? $(date +%T)" >> $l
[ -f $S/rmu48/after_$n.sh ] && . $S/rmu48/after_$n.sh          # продолжение под тем же замком
