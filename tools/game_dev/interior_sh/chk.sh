. @S@/env.sh; cd $S/int48/tools
nice python3 rm_bake.py rm_dispatch $S/ph/src $S/int48/room/ds/signs.json $S/int48/room/d1 --res 2048 --tex 56 --vert 40 --stage geo 2>&1 | tail -3 | cut -c1-200
nice python3 rm_check.py rm_dispatch $S/int48/room/d1/geo.pkl $S/int48/bld/dispatch_doors.glb 2>&1 | cut -c1-700
