. @S@/env.sh; cd $S/int48/tools; export CAM_NAMES=$S/int48/log/cam_names.json
for p in c 1w 2w 1e 2e; do nice -n 10 python3 rm_cams.py rm_abk_$p ../room/a$p/geo.pkl $(ls ../room/a$p/pack/*.json | head -1) 170,168 ../bld/abk.glb ../bld/abk_doors.glb 62 abk_ > ../log/cams_$p.txt 2> ../log/cams_$p.err; echo "rc $? $(date +%T)" >> ../log/cams_$p.err; done; echo КОНЕЦ >> ../log/cams_2e.err
