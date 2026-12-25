. @S@/env.sh; cd $S/int48/tools; NEED=2000; . $S/int48/lk.sh
for p in 1w c 1e 2w 2e; do nice -n 10 timeout 280 python3 rm_check.py rm_abk_$p $S/int48/room/a$p/geo.pkl $S/int48/bld/abk_doors.glb > $S/int48/log/achk_$p.txt 2>&1; echo "rc $?" >> $S/int48/log/achk_$p.txt; done; echo КОНЕЦ > $S/int48/log/achk.txt
