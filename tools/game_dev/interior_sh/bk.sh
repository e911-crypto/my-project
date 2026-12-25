# bk.sh <модуль> <папка табличек> <папка вывода> [ключи]
. @S@/env.sh; m=$1; sj=$2; o=$3; shift 3; cd $S/int48/tools; NEED=${NEED:-2000}; . $S/int48/lk.sh
python3 -I $S/int48/pm.py расчёт_$m nice -n 10 python3 rm_bake.py $m $S/ph/src $sj/signs.json $o --res 2048 --tex 56 --vert 40 --stage all "$@" > $S/int48/log/bake_$m.txt 2>&1; r=$?; echo "rc $r" >> $S/int48/log/bake_$m.txt; exit $r
