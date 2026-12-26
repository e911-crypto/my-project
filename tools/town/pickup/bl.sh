#!/bin/bash
# bv.sh <выход> <вид> <ширина> — пересобрать кузов УАЗа и снять глиняный вид (вид «-» — без пересборки: NB=1)
S=${S:-черновики}; cd $S/m48/cars; export PYTHONPATH=$S/cv_site:$S/bpy_site; mkdir -p out
[ -z "$NB" ] && { nice -n 5 python3 l2_all.py out/l2_body.glb ${M-l2_cab} 2>&1 | grep -a "граней\|Error\|error\|луч\|line" | cut -c1-200; }
while [ -n "$1" ]; do K=l2 nice -n 5 python3 vw.py "$1" "$2" "$3" ${F:-out/l2_body.glb} 2>&1 | grep -a "Error\|line" ; shift 3; done
