# memlog.sh <имя> — память процесса игры каждые 5 с рядом с последней строкой журнала
S=@S@; L=$S/m48/log/ssn_$1.txt; O=$S/m48/log/mem_$1.txt; : > $O; sleep 4
while ! grep -aq "^rc" $L 2>/dev/null; do p=$(pgrep -f "godot48/Godot.*--seasons=$S/m48/pic/$1 " | while read x; do [ "$(cat /proc/$x/comm)" = "Godot_v4.8-stab" ] && echo $x; done | head -1)
[ -n "$p" ] && echo "$(date -u +%T) $(awk '/VmRSS|VmSwap/{s+=$2; printf "%d ",$2/1024}END{printf "= %d",s/1024}' /proc/$p/status) своб.подк $(free -m | awk 'NR==3{print $4}') | $(tail -n 1 $L | tr -d '\033' | cut -c1-70)" >> $O; sleep 5; done
