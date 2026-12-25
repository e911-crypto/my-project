# shc.sh [шейдер…] — сборка шейдеров настоящим компилятором 4.8; без списка — все
. @S@/env.sh; export XDG_DATA_HOME=$S/m48/xdg_shc VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json; cd $S/m48/game
[ $# = 0 ] && set -- $(ls shaders/*.gdshader | sed 's|^|res://|')
timeout ${T:-110} xvfb-run -a $S/godot48/Godot_v4.8-stable_linux.x86_64 --path . --rendering-driver vulkan --rendering-method forward_plus --resolution 64x64 --audio-driver Dummy -s scripts/dev/shader_check.gd -- "$@" > $S/m48/log/shc.txt 2>&1
sed 's/\x1b\[[0-9;]*m//g' $S/m48/log/shc.txt | grep -a "SHADER ERROR\|параметров 0\|Failed\|rror:" -A1 | grep -v "^--" | head -${L:-30} | cut -c1-220; grep -ac "ШЕЙДЕР" $S/m48/log/shc.txt
