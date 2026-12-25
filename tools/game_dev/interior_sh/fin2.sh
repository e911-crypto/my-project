# fin2.sh — после пяти частей АБК: оболочка и створки в int48/game, импорт, запуск игры, 33 двери вместе с мебелью
. @S@/env.sh; L=$S/int48/log/fin2.txt; : > $L; export XDG_DATA_HOME=$S/int48/xdg; GD=$S/godot48/Godot_v4.8-stable_linux.x86_64
B=$S/int48/game/assets/models/buildings; I=$S/int48/game/.godot/imported
until grep -q "АБК КОНЕЦ" $S/int48/log/q5.txt; do sleep 20; done
for p in 1w c 1e 2w 2e; do [ -s $S/int48/game/assets/rooms/abk_$p.scn ] || { echo "нет части $p — остановка" >> $L; exit 1; }; done
for f in abk.glb abk.glb.parts.json abk_doors.glb; do cp $S/int48/bld/$f $B/$f.tmp && mv $B/$f.tmp $B/$f; done; rm -f $I/abk.glb-* $I/abk_doors.glb-* $B/abk.lights.json
cp $S/int48/bld/abk_doors_new.json $B/abk_doors.json.tmp && mv $B/abk_doors.json.tmp $B/abk_doors.json; python3 -I $S/ph/abk_flags.py $B/abk.glb >> $L 2>&1
( . $S/int48/lk.sh; cd $S/int48/game; python3 -I $S/int48/pm.py импорт_абк nice -n 10 timeout 1500 $GD --headless --path . --import > $S/int48/log/imp_abk.txt 2>&1; echo "rc импорта $? $(date +%T)" >> $L )
bash $S/int48/g.sh abk 900 --shot=none > $S/int48/log/g_abk_out.txt 2>&1; echo "запуск игры: $(tail -1 $S/int48/log/g_abk_out.txt) $(date +%T)" >> $L
bash $S/int48/dr.sh abk 0 32 > /dev/null 2>&1; echo "двери: свободны $(grep -c 'ничего не задевают 1' $S/int48/log/dr_abk.txt) из 33 $(date +%T)" >> $L
echo КОНЕЦ >> $L
