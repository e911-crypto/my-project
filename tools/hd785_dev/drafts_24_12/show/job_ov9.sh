# ждёт очередь: кузов со стыком канала в копию, затем пересечения новых узлов с соседями по частям
cd /home/user/my-project
flock $R/heavy.lock env WHOLE=body python3 tools/hd785_dev/show/swap_units.py $R/show/show_v9b.blend $R/show/show_v9.blend $R/show/f_body.blend > $R/show/v9b_swap.log 2>&1
for a in front_support,cowl,cab deck,deck_rails,stairway,exterior body,guards; do n=$(echo $a | tr , _)
 flock $R/heavy.lock env BLEND=$R/show/show_v9b.blend A=$a B= DEPTH=0.8 TOP=300 NP=300 timeout 420 python3 tools/blender/qa/overlap.py > $R/show/ov9_$n.txt 2>&1; echo "$n $? $(date +%H:%M:%S)"; done
