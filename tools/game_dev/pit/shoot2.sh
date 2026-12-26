#!/bin/bash
# карьер в работе → серия по временам года, суткам и погоде. Один, без соседей
cd /tmp/claude-0/s/718508550657/scratchpad/m48; . pit/env_k.sh; rm -f pic/srv/cmd.txt pic/srv/cmd.new pic/srv/s_*.png
RES=3840x2160 SS=1.0 bash kadr.sh старт --litter --jamlog
printf 'run %s %s 20 8\n' $PWD/pit/live.gd ${MIN:-14} > pic/srv/cmd.new; mv pic/srv/cmd.new pic/srv/cmd.txt
until grep -q "^ЖИВОЙ" log/ssn_srv.txt 2>/dev/null; do sleep 2; done; date +%T
printf 'run %s\nrun %s\nscale 1.0\n' $PWD/pit/dump_h.gd $PWD/pit/dustchk.gd > pic/srv/cmd.new; mv pic/srv/cmd.new pic/srv/cmd.txt
until [ ! -f pic/srv/cmd.txt ]; do sleep 1; done
