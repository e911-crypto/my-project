cd /home/user/my-project
bash $R/ex/lay.sh exhsens:xs_:4 >/dev/null 2>&1; for i in 0 1 2 3; do grep -a "зазор\|Error" $R/cab/xs_$i.log | cut -c1-210; done
python3 tools/hd785_dev/engine/eng_units.py build $R/n10 exhsens 2>&1 | grep -a "Error\|ИТОГО" | cut -c1-160
(python3 $R/ex/plotx.py 2>&1 | grep -a "PR\|Error"; python3 $R/ex/rep2.py 2>&1 | grep -a Error; BLEND=$R/ex/near2.blend LIM=0.4 GAP=1.5 python3 tools/blender/qa/cable_push.py > $R/ex/push.log 2>&1; grep -a "xs_sensor" $R/ex/push.log | cut -c1-150) &
(flock $R/heavy.lock python3 tools/hd785_dev/engine/eng_units.py swap $R/sim/st/eng_z.blend $R/n10 $R/sim/st/eng_z.blend exhsens > $R/n10/swapz.log 2>&1; tail -n 1 $R/n10/swapz.log | cut -c1-200) & wait
