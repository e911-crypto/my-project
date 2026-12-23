# быстрая сводка без сверления отверстий: все узлы в один файл → касания (болты в несверленых отверстиях — шум, отсеиваются при чтении)
cd /home/user/my-project; N=$R/n8/new
REQ=0 python3 tools/hd785_dev/engine/eng_units.py merge $R/n8/mrg $N/eng_q.blend $(cat $N/units_nh.txt) harness > $N/l_q.log 2>&1; echo "сводка код $? $(date +%H:%M:%S)"
BLEND=$N/eng_q.blend A='/.' B='/.' DEPTH=1.5 NP=400 TOP=1500 python3 tools/blender/qa/overlap.py > $N/ov_q.log 2>&1; grep -a "^PAIRS" $N/ov_q.log; date +%H:%M:%S
