# подключается (.): общий heavy.lock; условие координатора: MemAvailable + SwapFree ≥ 9 ГБ (ждёт до 8 часов)
exec 9>$R/heavy.lock; flock 9
for i in $(seq 1920); do a=$(awk '/^MemAvailable|^SwapFree/{s+=$2} END{print int(s/1024)}' /proc/meminfo); [ $a -ge 9216 ] && break; [ $i = 1920 ] && { echo "rc 75: памяти с подкачкой $a МБ"; exit 75; }; flock -u 9; sleep 15; flock 9; done
