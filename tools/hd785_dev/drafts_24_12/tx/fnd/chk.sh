. /tmp/claude-0/s/858335381994/scratchpad/env.sh; export OMP_NUM_THREADS=1; cd $R/tx/fnd
python3 b.py 2>&1 | grep 'ДЕТАЛЕЙ\|ДЕФ\|Error\|line'; python3 st.py 2>&1 | grep '^guards\|^deck\|рама\|Error'
Q=/home/user/my-project/tools/blender/qa; export BLEND=$R/tx/fnd/st.blend
(A=guards B=near DEPTH=0.2 python3 $Q/overlap.py > c1.txt 2>&1) &
(A=deck B=near DEPTH=0.2 python3 $Q/overlap.py > c2.txt 2>&1) &
(A=guards DEPTH=0.2 python3 $Q/overlap.py > c3.txt 2>&1) &
wait
(A=guards B=deck,tank,hyd_cooler_pipes DEPTH=0.2 python3 $Q/overlap.py > c4.txt 2>&1) &
(A=deck DEPTH=0.2 python3 $Q/overlap.py > c5.txt 2>&1) &
wait; for i in 1 2 3 4 5; do echo "== $i"; grep -E '^IN|PAIRS|Error' c$i.txt | sort -k2 -gr | head -${N:-30} | cut -c1-190; done
