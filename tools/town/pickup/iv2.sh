#!/bin/bash
# iv2.sh <выход> <вид> <ширина> — салон Hilux: пересобрать и снять глиняный вид; вид P — камера снимка салона
S=${S:-черновики}; cd $S/m48/cars; export PYTHONPATH=$S/cv_site:$S/bpy_site; mkdir -p out
[ -z "$NB" ] && { ST=1 nice -n 5 python3 hil_all.py out/hil_ins.glb ${M:-hil_in hil_in2} 2>&1 | grep -a "граней\|Error\|error\|луч\|line" | cut -c1-200; }
while [ -n "$1" ]; do v="$2"; [ "$v" = P ] && v=".12,1.318,-.62,.0276,1.1358,.3589,56.4"; K=hil PL=${PL-26} nice -n 5 python3 vw.py "$1" "$v" "$3" out/hil_ins.glb ${B:+out/hil_body.glb} 2>&1 | grep -a "Error\|line" ; shift 3; done
