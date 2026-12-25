# pk.sh <имя> [зонтик: копия игры]: упаковка + сборка сцены помещения в rmu48/game, без графики; под общей блокировкой, при free ≥ 4 ГБ
. @S@/env.sh; n=$1; export PYTHONPATH=$S/rmu48/tools:$S/int48/tools:$PYTHONPATH; cd $S/rmu48/tools; L=$S/rmu48/log/pk_$n.txt; echo "ждёт" > $L; . $S/rmu48/lk.sh; G=$S/rmu48/game; o=$S/rmu48/room/$n
nice python3 rm_pack.py $n $o $S/ph/src $G > $L 2>&1; echo "rc упаковки $?" >> $L
cd $G; nice timeout 1500 $S/godot48/Godot_v4.8-stable_linux.x86_64 --headless --path . -s scripts/dev/room_build.gd -- $n $o/pack/ >> $L 2>&1; echo "rc сборки $?" >> $L
