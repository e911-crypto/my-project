# bld.sh <AO> <имена…> — пересобрать здания в $S/int48/bld (в игру не копирует)
. @S@/env.sh; ao=$1; shift; mkdir -p $S/int48/bld
for n in "$@"; do t0=$(date +%s); BLD_OUT=$S/int48/bld PREVIEW=0 AO_SAMPLES=$ao flock $R/heavy.lock nice -n 10 python3 $S/int48/tools/buildings.py -- $S/int48/bld $n > $S/int48/log/b_$n.txt 2>&1; echo "$n rc $? $(( $(date +%s) - t0 )) с" >> $S/int48/log/bld.txt; done; echo КОНЕЦ >> $S/int48/log/bld.txt
