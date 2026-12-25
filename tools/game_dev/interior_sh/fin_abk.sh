# fin_abk.sh — после расчёта света: упаковка пяти частей АБК, установка оболочки и створок, пределы дверей
. @S@/env.sh; L=$S/int48/log/fin_abk.txt; : > $L; B=$S/int48/game/assets/models/buildings; I=$S/int48/game/.godot/imported
for p in 1w c 1e 2w 2e; do
 while ! grep -q "расчёт $p rc" $S/int48/log/q3.txt; do grep -q КОНЕЦ $S/int48/log/q3.txt && { echo "очередь расчёта остановилась до $p" >> $L; exit 1; }; sleep 20; done
 grep -q "расчёт $p rc 0" $S/int48/log/q3.txt || { echo "расчёт $p не удался" >> $L; exit 1; }
 bash $S/int48/pk.sh abk_$p $S/int48/room/a$p; echo "$p: $(grep '^rc' $S/int48/log/pk_abk_$p.txt | tr '\n' ' ') $(date +%T)" >> $L
done
for f in abk.glb abk.glb.parts.json abk_doors.glb; do cp $S/int48/bld/$f $B/$f.tmp && mv $B/$f.tmp $B/$f; done; rm -f $I/abk.glb-* $I/abk_doors.glb-* $B/abk.lights.json
cp $S/int48/bld/abk_doors_new.json $B/abk_doors.json.tmp && mv $B/abk_doors.json.tmp $B/abk_doors.json; python3 -I $S/ph/abk_flags.py $B/abk.glb >> $L 2>&1
echo КОНЕЦ >> $L
