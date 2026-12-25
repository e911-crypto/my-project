. @S@/env.sh; cd $S/int48/tools
for p in "$@"; do echo "== $p"; nice -n 5 python3 rm_bake.py rm_abk_$p $S/ph/src $S/int48/room/abk/signs.json $S/int48/room/a$p --res 2048 --tex 56 --vert 40 --stage geo --fast 2>&1 | grep -v "Deprec\|use_nodes" | tail -7 | cut -c1-330; done
