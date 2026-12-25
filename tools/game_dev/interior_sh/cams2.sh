# cams2.sh <модуль без rm_room_> <x,z,поворот> <оболочка> <двери> <угол> — точки съёмки комнаты городка
. @S@/env.sh; cd $S/int48/tools; export CAM_NAMES=$S/int48/log/cam_names2.json; B=$S/int48/game/assets/models/buildings; n=$1
q() { [ "$1" = - ] && echo - || echo $B/$1; }
nice -n 10 python3 rm_cams.py rm_room_$n ../room/f_$n/geo.pkl $(ls ../room/f_$n/pack/*.json | head -1) $2 $(q $3) $(q $4) $5 kamp_$n > ../log/cams_$n.txt 2> ../log/cams_$n.err; echo "rc $?" >> ../log/cams_$n.err
