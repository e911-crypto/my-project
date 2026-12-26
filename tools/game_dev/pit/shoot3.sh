#!/bin/bash
# карьер в работе → серия по временам года, суткам и погоде. Один, без соседей
cd /tmp/claude-0/s/718508550657/scratchpad/m48; . pit/env_k.sh; rm -f pic/srv/cmd.txt pic/srv/cmd.new pic/srv/s_*.png
RES=3840x2160 SS=1.0 bash kadr.sh старт --litter --jamlog
printf "run %s %s 20 2\nrun %s %s 20 20 rain\n" $PWD/pit/live.gd ${MIN:-20} $PWD/pit/live.gd ${MIN2:-6} > pic/srv/cmd.new; mv pic/srv/cmd.new pic/srv/cmd.txt
until grep -q "^ЖИВОЙ КАРЬЕР rain" log/ssn_srv.txt 2>/dev/null; do pgrep -f "gd_kadr/godot.*pic/srv" >/dev/null || { [ $SECONDS -gt 60 ] && echo СЕРВЕР УПАЛ && exit 1; }; sleep 2; done; date +%T
printf 'run %s\nrun %s\nscale 1.0\n' $PWD/pit/dump_h.gd $PWD/pit/dustchk.gd > pic/srv/cmd.new; mv pic/srv/cmd.new pic/srv/cmd.txt
until [ ! -f pic/srv/cmd.txt ]; do sleep 1; done
