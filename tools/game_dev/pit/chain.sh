#!/bin/bash
# chain.sh <очередь> [команды перед ней…] — ждёт конца текущей очереди и начинает следующую
cd /tmp/claude-0/s/718508550657/scratchpad/m48
while pgrep -f "pit/runq2.sh" > /dev/null; do sleep 1; done
[ -n "$2" ] && printf '%s\n' "${@:2}" > pit/extra.txt
exec bash pit/runq2.sh $1 >> log/runq.txt 2>&1
