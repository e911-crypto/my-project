# tex.sh [fix] <имена…> — сверка (и починка) текстур сцен; ≈0,5 ГБ
. @S@/env.sh; cd $S/int48/game; export XDG_DATA_HOME=$S/int48/xdg; F=""; [ "$1" = fix ] && { F=fix; shift; }; A=""
for n in "$@"; do A="$A $n=$(ls $S/int48/room/*/pack/$n.json | tail -1)"; done
python3 -I $S/int48/pm.py текстуры nice -n 10 timeout 400 $S/godot48/Godot_v4.8-stable_linux.x86_64 --headless --path . -s scripts/dev/room_tex.gd -- $F $A 2>&1 | grep -a "текстур\|нет картинки\|сохранено\|ТЕКСТУР\|SCRIPT\|Parse\|GDScript"
