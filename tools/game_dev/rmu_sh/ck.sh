. @S@/env.sh; n=$1; export PYTHONPATH=$S/rmu48/tools:$S/int48/tools:$PYTHONPATH; cd $S/rmu48/tools
nice -n 5 python3 $S/int48/tools/rm_check.py rm_$n $S/rmu48/room/$n/geo.pkl $S/rmu48/bld/$2 > $S/rmu48/log/ck_$n.txt 2>&1; echo "rc $?" >> $S/rmu48/log/ck_$n.txt
