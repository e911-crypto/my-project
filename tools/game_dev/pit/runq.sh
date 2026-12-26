#!/bin/bash
# очередь кадров: ждёт каждый до 15 мин, переводит в jpg; строки: фары|вид|имя
cd /tmp/claude-0/s/718508550657/scratchpad/m48
one(){ n=$1; for i in $(seq 1 450); do grep -q "^КАДР $n " log/ssn_srv.txt && { sleep 1; echo "ГОТОВ $2 $(python3 out.py pic/srv/$n.png $2 | tail -1) $(date +%T)"; return; }; pgrep -f "gd_kadr/godot.*pic/srv" > /dev/null || { echo "СЕРВЕР УПАЛ на $n"; exit 1; }; sleep 2; done; echo "НЕ ДОЖДАЛСЯ $n"; }
one s_rassvet 109_karier_rassvet; one s_noch 110_karier_noch
while IFS='|' read -r L V N; do
  while [ -f pic/srv/cmd.txt ]; do sleep 1; done
  { [ -f pit/extra.txt ] && cat pit/extra.txt && rm pit/extra.txt; [ -n "$L" ] && echo "run $PWD/pit/lights.gd $L"; echo "$V"; } > pic/srv/cmd.new; mv pic/srv/cmd.new pic/srv/cmd.txt; one ${V%%:*} $N
done < pit/ochered.txt
echo "ОЧЕРЕДЬ КОНЧИЛАСЬ"
