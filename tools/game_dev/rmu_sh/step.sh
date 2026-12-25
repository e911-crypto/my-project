# step.sh <части…> — после расчёта: упаковка (numpy) → pauza → дождаться конца съёмки → импорт, сборка .scn, запуск игры без графики → снять pauza. Всё под одним heavy.lock. Итог — log/step.txt
. @S@/env.sh; T=$S/rmu48/log/step.txt; G=$S/rmu48/game; GD=$S/godot48/Godot_v4.8-stable_linux.x86_64; say() { echo "$(date +%T) $*" >> $T; }
export PYTHONPATH=$S/rmu48/tools:$S/int48/tools:$PYTHONPATH XDG_DATA_HOME=$S/rmu48/xdg; mkdir -p $XDG_DATA_HOME; echo "$(date +%T) ждёт замок: $*" > $T; [ -n "$NOLOCK" ] || . $S/rmu48/lk.sh; OK=""
for n in "$@"; do grep -q "^rc 0" $S/rmu48/log/bake_$n.txt || { say "$n: нет расчёта"; continue; }; cd $S/rmu48/tools; nice python3 rm_pack.py $n $S/rmu48/room/$n $S/ph/src $G > $S/rmu48/log/pk_$n.txt 2>&1; r=$?; say "$n: упаковка rc $r"; rm -f $S/rmu48/room/$n/dn_in.npy $S/rmu48/room/$n/dn_out.npy; [ $r = 0 ] && OK="$OK $n"; done
[ -z "$OK" ] && { say "КОНЕЦ: упаковывать нечего"; exit 1; }
mine=0; [ -e $S/m48/pauza ] || { echo "rmu48 $(date +%T)" > $S/m48/pauza; mine=1; }; off() { [ $mine = 1 ] && rm -f $S/m48/pauza; mine=0; }; trap off EXIT INT TERM; say "pauza (моя: $mine)"
if [ -n "$VW" ] && pgrep -f -- '--seasons=' > /dev/null; then say "пока идёт съёмка — просмотр $VW"; NOLOCK=1 SGD=$VSG bash $S/rmu48/vws.sh $VW "$VC"; say "просмотр: $(tail -n 1 $S/rmu48/log/vws_$VW.txt)"; fi
while pgrep -f -- '--seasons=' > /dev/null; do sleep 3; done; say "съёмки нет, Godot"
cd $G; gd() { l=$1; t=$2; shift 2; pgrep -f -- '--seasons=' > /dev/null && { say "съёмка началась — $l не запускаю"; return 90; }; nice timeout $t $GD --headless --path . "$@" > $S/rmu48/log/$l.txt 2>&1; }
gd imp 1500 --import; r=$?; say "импорт rc $r"; [ $r = 0 ] || exit 1
for n in $OK; do gd build_$n 1500 -s scripts/dev/room_build.gd -- $n $S/rmu48/room/$n/pack/; say "$n: сборка rc $? $(grep -a '^СБОРКА' $S/rmu48/log/build_$n.txt)"; [ -f $G/assets/rooms/$n.scn ] && rm -f $S/rmu48/room/$n/pack/$n.bin; done
gd chk 60 --check-only -s res://scripts/world/room_set.gd; say "room_set.gd rc $? $(grep -a 'Error' $S/rmu48/log/chk.txt | head -n 2 | tr '\n' ' ')"
gd game ${GT:-150} -- --newgame; say "игра rc $?"; off; say "pauza снята"
sed -i 's/\x1b\[[0-9;]*m//g' $S/rmu48/log/game.txt; say "ошибок скриптов: $(grep -ac 'SCRIPT ERROR' $S/rmu48/log/game.txt)"; echo КОНЕЦ >> $T
cd $S/rmu48/tools; for n in rmu_off rmu_shop store_in; do [ $S/rmu48/log/cams_$n.txt -nt $S/rmu48/room/$n/geo.pkl ] || nice python3 cams.py $n $S/rmu48/room/$n/geo.pkl > $S/rmu48/log/cams_$n.txt 2>&1; done; echo "виды проверены" >> $T
