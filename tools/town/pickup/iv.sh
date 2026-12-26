#!/bin/bash
# iv.sh <выход> <вид> <ширина> … — собрать салон УАЗа и снять; NB=1 — без сборки; B=1 — вместе с кузовом
S=${S:-черновики}; cd $S/m48/cars; export PYTHONPATH=$S/cv_site:$S/bpy_site
[ -z "$NB" ] && { nice -n 5 python3 uaz_all.py out/uaz_in.glb ${M:-uaz_in uaz_in2} 2>&1 | grep -a "граней\|Error\|error\|line" | cut -c1-150; }
F="out/uaz_in.glb"; [ -n "$B" ] && F="$F out/uaz_body.glb"
while [ -n "$1" ]; do PL=${PL:-12} nice -n 5 python3 vw.py "$1" "$2" "$3" $F 2>&1 | grep -a "Error\|line"; shift 3; done
