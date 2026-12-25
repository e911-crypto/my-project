# ldc.sh — все сценарии игры загружаются настоящим движком (ошибки разбора)
. @S@/env.sh; cd $S/m48/game
XDG_DATA_HOME=$S/m48/xdg_ldc timeout ${T:-100} $S/godot48/Godot_v4.8-stable_linux.x86_64 --headless --path . res://scripts/dev/load_check.tscn -- "$@" > $S/m48/log/ldc.txt 2>&1
sed 's/\x1b\[[0-9;]*m//g' $S/m48/log/ldc.txt | grep -a "SCRIPT ERROR\|Parse Error\|НЕ СОБРАН\|СЦЕНАРИЕВ\|at: GDScript" | head -${L:-24} | cut -c1-260
