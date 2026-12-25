# pk.sh <имя> <папка расчёта>: упаковка → импорт новых картинок → сборка сцены → сверка текстур (копия int48/game, без графики, под общей блокировкой)
. @S@/env.sh; cd $S/int48/tools; L=$S/int48/log/pk_$1.txt; case $1 in room_camp*) D=2500;; room_*) D=1100;; *) D=3300;; esac; NEED=${NEED:-$D}; . $S/int48/lk.sh; export XDG_DATA_HOME=$S/int48/xdg; GD=$S/godot48/Godot_v4.8-stable_linux.x86_64
python3 -I $S/int48/pm.py упаковка_$1 nice -n 10 python3 rm_pack.py $1 $2 $S/ph/src $S/int48/game > $L 2>&1; echo "rc упаковки $?" >> $L
bash $S/int48/imp_fix.sh >> $L 2>&1; cd $S/int48/game; python3 -I $S/int48/pm.py импорт_$1 nice -n 10 timeout 1500 $GD --headless --path . --import >> $L 2>&1; echo "rc импорта $?" >> $L
python3 -I $S/int48/pm.py сборка_$1 nice -n 10 timeout 1500 $GD --headless --path . -s scripts/dev/room_build.gd -- $1 $2/pack/ >> $L 2>&1; echo "rc сборки $?" >> $L
bash $S/int48/tex.sh $1 > $S/int48/log/tex_$1.txt 2>&1; grep -q "ОСТАЛОСЬ БЕЗ ТЕКСТУР 0" $S/int48/log/tex_$1.txt; echo "rc текстур $?" >> $L
[ "$(grep -c '^rc .* 0$' $L)" = 4 ] && [ -s $S/int48/game/assets/rooms/$1.scn ] && rm -f $2/dn_in.npy $2/dn_out.npy $2/pack/*.bin; true
