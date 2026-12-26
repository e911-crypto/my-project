# стенд машин: bash pit/car.sh hilux,l200 ["x,y,z,tx,ty,tz;…"]  → v/car_<вид>_<i>.png
S=/tmp/claude-0/s/718508550657/scratchpad; cd $S/m48/game; export MESA_SHADER_CACHE_MAX_SIZE=6G XDG_DATA_HOME=$S/m48/xdg_ice VK_ICD_FILENAMES=$S/lvp/lvp_icd.json
timeout ${T:-170} xvfb-run -a -s "-screen 0 1600x900x24" $S/gd_kadr/godot --path . --rendering-driver vulkan --rendering-method forward_plus --resolution 1600x900 --audio-driver Dummy res://scripts/dev/zz_car.tscn -- $S/m48/v/car $* > $S/m48/log/car.txt 2>&1
grep -a "ERROR\|СТЕНД" $S/m48/log/car.txt | sort | uniq -c | head -${L:-8} | cut -c1-220
