# ham.sh <имя> <позы> [ключи] — Свинёнок крупно → pic/<имя>
S=@S@; export XDG_DATA_HOME=$S/m48/xdg_air VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json; cd $S/m48/game; N=$1; ST=$2; shift 2
timeout ${T:-200} xvfb-run -a $S/godot48/Godot_v4.8-stable_linux.x86_64 --path . --rendering-driver vulkan --rendering-method forward_plus --resolution ${RES:-1280x960} --audio-driver Dummy res://scripts/dev/cat_test.tscn -- --poses="$ST" --out=$S/m48/pic/$N "$@" > $S/m48/log/cat_$N.txt 2>&1; echo "rc $?" >> $S/m48/log/cat_$N.txt
