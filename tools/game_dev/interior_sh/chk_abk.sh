. @S@/env.sh; cd $S/int48/tools
for p in "$@"; do echo "== $p"; nice -n 5 python3 rm_check.py rm_abk_$p $S/int48/room/a$p/geo.pkl $S/int48/bld/abk_doors.glb > $S/int48/log/chk_$p.txt 2>&1; echo "rc $?" >> $S/int48/log/chk_$p.txt; done
