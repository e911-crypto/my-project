. @S@/env.sh; cd $S/int48; export XDG_DATA_HOME=$S/int48/xdg; L=$S/int48/log/texall.txt; : > $L; NEED=950; . $S/int48/lk.sh
( cd game; python3 -I $S/int48/pm.py импорт_комнаты nice -n 10 timeout 1500 $S/godot48/Godot_v4.8-stable_linux.x86_64 --headless --path . --import > $S/int48/log/imp_rooms.txt 2>&1; echo "rc импорта $?" >> $L )
N="room_wc_m room_wc_f room_shower_m room_shower_f room_laundry room_living_a room_living_b room_living_c room_living_d"; bash tex.sh fix $N >> $L 2>&1; echo "--- повторно" >> $L; bash tex.sh $N 2>/dev/null >> $L; echo КОНЕЦ >> $L
