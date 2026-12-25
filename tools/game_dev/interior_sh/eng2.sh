. @S@/env.sh; cd $S/int48; until grep -q "ДВЕРИ КОНЕЦ" log/eng_camp2.txt; do sleep 5; done; mv log/eng_camp2.txt log/eng_camp2a.txt; bash camp_eng.sh camp2 room_shower_m:3 room_wc_m:3
