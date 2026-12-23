cd /home/user/my-project; N=$R/n8/new
REQ=1 python3 tools/hd785_dev/engine/eng_units.py merge $R/n8/mrg $N/eng_new.blend $(cat $N/units_nh.txt) harness > $N/l_merge.log 2>&1; echo "сборка код $? $(date +%H:%M:%S)"
grep -a "НЕ НАЙДЕН\|НЕ ВЫПОЛНЕНО\|Error\|СТОП" $N/l_merge.log | cut -c1-200 | head -30; ls -la $N/eng_new.blend | cut -c20-140
[ -f $N/eng_new.blend ] && BLEND=$N/eng_new.blend A='/.' B='/.' DEPTH=1.0 NP=400 TOP=900 python3 tools/blender/qa/overlap.py > $N/ov_eng4.log 2>&1; grep -a "^PAIRS" $N/ov_eng4.log; date +%H:%M:%S
