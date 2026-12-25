# geo_camp.sh <вариант…> — геометрия и проверка модулей городка (без расчёта света), по одному, при free ≥ 3 ГБ
. @S@/env.sh; cd $S/int48/tools; B=$S/int48/game/assets/models/buildings
for v in "$@"; do
 while [ $(free -m | awk '/^Mem/{print $7}') -lt 3000 ]; do sleep 10; done
 case $v in wing|bar|block) m=rm_camp_$v; d=$S/int48/x/${v}_doors.glb;; wc_m|wc_f) m=rm_camp_$v; d=$B/room_${v}_doors.glb;; sh_m|sh_f) m=rm_camp_$v; d=$S/int48/x/leaf/room_shower_${v#sh_}_doors.glb;; lau) m=rm_camp_lau; d=$B/room_laundry_doors.glb;; *) m=rm_living_$v; d=$B/room_living_doors.glb;; esac
 o=$S/int48/room/k_$v; mkdir -p $o; nice -n 15 python3 rm_bake.py $m $S/ph/src $S/int48/room/camp2/signs.json $o --res 1024 --tex 56 --vert 40 --stage geo --fast > $S/int48/log/geo_$v.txt 2>&1; echo "geo rc $?" >> $S/int48/log/geo_$v.txt
 nice -n 15 python3 rm_check.py $m $o/geo.pkl $d > $S/int48/log/chk_$v.txt 2>&1; echo "rc $?" >> $S/int48/log/chk_$v.txt
done
echo КОНЕЦ >> $S/int48/log/geo_camp.txt
