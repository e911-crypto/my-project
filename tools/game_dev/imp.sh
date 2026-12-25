. @S@/env.sh; cd $S/m48/game
XDG_DATA_HOME=$S/m48/xdg timeout ${T:-7200} $S/godot48/Godot_v4.8-stable_linux.x86_64 --headless --path . --import > $S/m48/log/$1.txt 2>&1; echo "rc $?" >> $S/m48/log/$1.txt
