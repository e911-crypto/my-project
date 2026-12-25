# bake.sh <модуль> <папка табличек> <папка вывода> [ключи]
. @S@/env.sh; m=$1; sj=$2; o=$3; shift 3; cd $S/int48/tools
flock $R/heavy.lock nice -n 12 python3 rm_bake.py $m $S/ph/src $sj/signs.json $o --res 2048 --tex 56 --vert 40 --stage all "$@" > $S/int48/log/bake_$m.txt 2>&1; echo "rc $?" >> $S/int48/log/bake_$m.txt
