#!/bin/bash
# карьер в работе: сервер → живой прогон → черновики. Один, без соседей
cd /tmp/claude-0/s/718508550657/scratchpad/m48; . pit/env_k.sh; rm -f pic/srv/cmd.txt pic/srv/cmd.new
RES=3840x2160 SS=1.0 bash kadr.sh старт --litter --jamlog
printf 'run %s 12 20 8\n' $PWD/pit/live.gd > pic/srv/cmd.new; mv pic/srv/cmd.new pic/srv/cmd.txt
until grep -q "^ЖИВОЙ" log/ssn_srv.txt 2>/dev/null; do sleep 2; done; date +%T
(echo "scale 0.2"; cat pit/v1.txt) > pic/srv/cmd.new; mv pic/srv/cmd.new pic/srv/cmd.txt
