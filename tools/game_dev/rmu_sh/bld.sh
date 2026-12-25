. @S@/env.sh; cd $S/rmu48; BLD_OUT=$S/rmu48/bld PREVIEW=${P:-0} AO_SAMPLES=${AO:-6} nice -n 10 python3 $S/rmu48/run_bld.py $1 > $S/rmu48/log/b_$1.txt 2>&1; echo "rc $?" >> $S/rmu48/log/b_$1.txt
