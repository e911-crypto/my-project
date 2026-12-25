# lt.sh <имя> [ключи] — свет без картинки
. @S@/env.sh; n=$1; shift; export XDG_DATA_HOME=$S/m48/xdg_lt; cd $S/m48/game
timeout 240 $S/godot48/Godot_v4.8-stable_linux.x86_64 --headless --path . --fixed-fps 24 -- --shot=none --newgame --hour=23 --month=6 --weather=clear --nohud --gfx=2 --lighttest "$@" > $S/m48/log/lt_$n.txt 2>&1; echo "rc $?" >> $S/m48/log/lt_$n.txt
