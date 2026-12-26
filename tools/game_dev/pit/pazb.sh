# ПАЗ: салон, кузов, импорт, стенд. bash pit/pazb.sh <s|m|-> "<виды>" <лист> [дождь]
S=/tmp/claude-0/s/718508550657/scratchpad; cd $S/m48/cars; A=$S/m48/game/assets/models/pazn; X(){ grep -v "Draco\|MeshOpt\||"; }
[[ $1 == *s* ]] && PYTHONPATH=$S/bpy_site:$S/cv_site python3 paz_salon.py $A/salon.glb 2>&1 | X | tail -1
[[ $1 == *f* ]] && PYTHONPATH=$S/bpy_site:$S/cv_site python3 paz_front.py $A/front.glb 2>&1 | X | tail -1
[[ $1 == *m* ]] && PYTHONPATH=$S/bpy_site:$S/cv_site python3 paz_make.py $PWD/paz_n.blend $A/paz.glb 2>&1 | grep -a "Error\|^body\|^salon"
cd $S/m48; [[ $1 != - ]] && XDG_DATA_HOME=$S/m48/xdg_shc timeout 300 $S/godot48/Godot_v4.8-stable_linux.x86_64 --headless --path game --import > log/imp.txt 2>&1; grep -aE "Parse|SCRIPT ERROR" log/imp.txt | sort | uniq -c | head -5
rm -f v/car_paz_*.png; T=230 bash pit/car.sh ${K:-paz} "$2" $4 > /dev/null 2>&1; grep -a "SCRIPT ERROR" log/car.txt | grep -v "'roads'\|ground_at" | sort | uniq -c | head -5
PYTHONPATH=$S/cv_site python3 tools_py/sheet.py $3 2 960 540 $(ls v/car_${K:-paz}_*.png | sort -V)
