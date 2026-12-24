timeout 118 python3 $R/tx/fx/rs.py 2>&1 | grep -aE "ИТОГ|Error|line " | grep -av "ближайший"
timeout 100 python3 $R/tx/fx/gd.py 2>&1 | grep -aE "Error|line "; python3 $R/tx/fx/bn.py 2>&1 | grep -aE "Error"
export BLEND=$R/tx/fx/bn.blend
(NP=3 TOP=200 DEPTH=0.3 A='cooling' B='guards,chassis,stairway,deck,cowl' python3 tools/blender/qa/overlap.py > $R/tx/fx/o1.txt 2>&1 & NP=3 TOP=200 DEPTH=0.5 A='cooling' B='cooling' python3 tools/blender/qa/overlap.py > $R/tx/fx/o2.txt 2>&1 & wait)
for i in 1 2; do echo "== $i"; grep -aE "^ *IN|PAIRS|Error" $R/tx/fx/o$i.txt | sort -k2 -rn | head -20 | cut -c1-170; done
