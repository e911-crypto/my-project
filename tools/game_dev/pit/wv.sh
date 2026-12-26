# wv.sh <png> [камера] [цель] — стенд дворника
S=/tmp/claude-0/s/718508550657/scratchpad; export XDG_DATA_HOME=$S/m48/xdg_shc VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json
timeout 100 xvfb-run -a $S/godot48/Godot_v4.8-stable_linux.x86_64 --path $S/m48/game --rendering-driver vulkan --rendering-method forward_plus --resolution 1600x900 --audio-driver Dummy -s $S/m48/pit/wview.gd -- "$@" > $1.txt 2>&1; grep -a "ГРАНЕЙ\|КАДР\|wiper_model\|wview" $1.txt | head
