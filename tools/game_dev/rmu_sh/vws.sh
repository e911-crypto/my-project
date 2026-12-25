# vws.sh <модуль> "имя:x,y,z,tx,ty,tz,fov …" [Ш В]: несколько видов за один запуск под heavy.lock; сторож останавливает СВОЙ просмотр при > 1,5 ГБ
. @S@/env.sh; p=$1; export CAMS="$2"; export PYTHONPATH=$S/rmu48/tools:$S/int48/tools:$PYTHONPATH; cd $S/rmu48/tools; L=$S/rmu48/log/vws_$p.txt; echo "ждёт" > $L; [ -n "$NOLOCK" ] || . $S/rmu48/lk.sh          # NOLOCK=1 — замок уже держит вызвавший сценарий
[ $S/rmu48/room/$p/slim.npz -nt $S/rmu48/room/$p/geo.pkl ] || nice python3 slim.py $S/rmu48/room/$p/geo.pkl $S/rmu48/room/$p/slim.npz >> $L 2>&1
ALL="$CAMS"; for CAMS in $ALL; do export CAMS          # по одному виду за запуск: память между видами не копится
nice -n 6 python3 view.py $S/rmu48/room/$p/slim.npz $S/rmu48/room/${SGD:-signs}/signs.png $S/rmu48/vw/v_x.png 0 1.7 0 1 1.7 0 70 ${3:-1280} ${4:-720} >> $L 2>&1 & v=$!; m=0
while kill -0 $v 2>/dev/null; do r=$(awk '/^VmRSS/{print int($2/1024)}' /proc/$v/status 2>/dev/null); [ "${r:-0}" -gt $m ] && m=$r; [ "${r:-0}" -gt 1536 ] && { kill $v; echo "остановлен сторожем: $r МБ" >> $L; }; sleep 1; done
wait $v; echo "${CAMS%%:*} rc $? пик $m МБ" >> $L; done; echo "rc виды закончены" >> $L
