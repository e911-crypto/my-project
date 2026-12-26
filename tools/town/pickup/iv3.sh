#!/bin/bash
# iv2.sh <выход> <вид> <ширина> — салон L200: пересобрать и снять глиняный вид; вид P — камера снимка салона
S=${S:-черновики}; cd $S/m48/cars; export PYTHONPATH=$S/cv_site:$S/bpy_site; mkdir -p out
[ -z "$NB" ] && { ST=1 nice -n 5 python3 l2_all.py out/l2_ins.glb ${M:-l2_in l2_in2} 2>&1 | grep -a "граней\|Error\|error\|луч\|line" | cut -c1-200; }
while [ -n "$1" ]; do v="$2"; [ "$v" = I ] && v=".356,1.533,-.596,.1081,1.0806,.2606,78.5"; [ "$v" = A ] && v=".368,1.422,-.413,.2254,1.0767,.5146,65.1"; K=l2 PL=${PL-26} nice -n 5 python3 vw.py "$1" "$v" "$3" out/l2_ins.glb ${B:+out/l2_body.glb} 2>&1 | grep -a "Error\|line" ; shift 3; done
