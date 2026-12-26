#!/bin/bash
# готовит сцену: шары у ограды и вихрь, затем очередь кадров
cd /tmp/claude-0/s/718508550657/scratchpad/m48
for i in $(seq 1 200); do grep -aq "ЖДУ КОМАНД" log/ssn_srv.txt && break; sleep 2; done
printf "run %s/pit/tumble.gd 286 262 9 0.6 -7.5 14\nrun %s/pit/devil.gd 78 -352 1.1 14 70\n" "$PWD" "$PWD" > pit/extra.txt
exec bash pit/runq2.sh pit/oc9.txt
