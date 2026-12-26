#!/bin/bash
# очередь кадров: ждёт каждый до 15 мин, переводит в jpg; строки: фары|вид|имя. Вторым словом — уже отправленный кадр
cd /tmp/claude-0/s/718508550657/scratchpad/m48
cnt(){ grep -c "^КАДР $1 " log/ssn_srv.txt; }
one(){ n=$1; for i in $(seq 1 450); do [ "$(cnt $n)" -gt "${3:-0}" ] && { sleep 1; echo "ГОТОВ $2 $(python3 out.py pic/srv/$n.png $2 | tail -1) $(date +%T)"; return; }; pgrep -f "gd_kadr/godot.*pic/srv" > /dev/null || { echo "СЕРВЕР УПАЛ на $n"; exit 1; }; sleep 2; done; echo "НЕ ДОЖДАЛСЯ $n"; }
[ -n "$2" ] && one $2 $3
while IFS='|' read -r L V N; do
  while [ -f pic/srv/cmd.txt ]; do sleep 1; done
  K=$(cnt ${V%%:*}); { [ -f pit/extra.txt ] && cat pit/extra.txt && rm pit/extra.txt; IFS=: read -r _ mo da ho we _ _ _ _ vw _ <<< "$V"; echo "run $PWD/pit/lights.gd $mo $da $ho $we $vw"; echo "$V"; } > pic/srv/cmd.new; mv pic/srv/cmd.new pic/srv/cmd.txt; one ${V%%:*} $N $K
done < $1
echo "ОЧЕРЕДЬ КОНЧИЛАСЬ"
