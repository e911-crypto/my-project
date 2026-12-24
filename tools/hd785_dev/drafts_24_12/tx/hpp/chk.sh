# S и R заданы средой (HD785_HANDOFF 5.23); export OMP_NUM_THREADS=1; cd $R/tx/hpp
python3 b.py 2>&1 | grep 'ДЕТАЛЕЙ\|ДЕФ\|Error\|error\|line'; python3 st.py 2>&1 | grep '^near\|^tank\|^hyd\|Error'
Q=/home/user/my-project/tools/blender/qa
(BLEND=$R/tx/hpp/st.blend A=hyd_hoist_pipes B=near DEPTH=0.2 python3 $Q/overlap.py > c1.txt 2>&1) &
(BLEND=$R/tx/hpp/st.blend A=hyd_hoist_pipes B=tank,hyd_hoist_valve DEPTH=0.2 python3 $Q/overlap.py > c2.txt 2>&1) &
(BLEND=$R/tx/hpp/st.blend A=hyd_hoist_pipes DEPTH=0.2 python3 $Q/overlap.py > c3.txt 2>&1) &
(BLEND=$R/tx/hpp/st.blend A=tank,hyd_hoist_valve B=near DEPTH=0.3 python3 $Q/overlap.py > c4.txt 2>&1) &
wait; for i in 1 2 3 4; do echo "== $i"; grep -E '^IN|PAIRS|Error' c$i.txt | sort -k2 -gr | head -${N:-25} | cut -c1-170; done
