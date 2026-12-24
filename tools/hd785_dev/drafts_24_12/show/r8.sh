# r8.sh <blend> <папка> <RX> <RY> <SPP> — 8 кадров с замером памяти
t=$(date +%s); mkdir -p $2; RX=$3 RY=$4 SPP=$5 SKY=${SKY:-2.6} SUN=${SUN:-6.5} VIEWS=${VIEWS:-std} flock $R/heavy.lock python3 /home/user/my-project/tools/hd785_dev/show/photo_view.py $1 $2 > $2/log.txt 2>&1 & p=$!; m=0
while kill -0 $p 2>/dev/null; do q=$(ps -eo rss,args | grep "[p]hoto_view.py" | sort -rn | head -1 | awk '{print int($1/1000)}'); [ "${q:-0}" -gt $m ] && m=$q; sleep 2; done
echo "пик памяти $m МБ, подкачка $(free -m | awk '/Swap/{print $3}') МБ, $(( $(date +%s)-t )) с"; grep "DONE\|Error" $2/log.txt
