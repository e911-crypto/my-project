#!/bin/bash
# дождаться кадра, который уже снимается, остановить старый сервер (свой процесс) и поднять карьер на новой сборке
cd /tmp/claude-0/s/718508550657/scratchpad/m48
kill $1 2>/dev/null
for i in $(seq 1 200); do grep -q "^КАДР abk_nachalnik " log/ssn_srv.txt && { sleep 1; echo "ГОТОВ 122_abk_nachalnik $(python3 out.py pic/srv/abk_nachalnik.png 122_abk_nachalnik | tail -1) $(date +%T)" >> log/runq.txt; break; }; sleep 2; done
kill $2; while kill -0 $2 2>/dev/null; do sleep 1; done; sleep 2
cp log/ssn_srv.txt log/ssn_srv_old.txt; bash pit/shoot3.sh > log/shoot.txt 2>&1
echo "ГОТОВ карьер_живой $(date +%T)" >> log/runq.txt
