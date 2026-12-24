(cd $R/tx/ctrl; python3 redo.py c4.blend 25 "T.build_sensors(c,M)") > $R/tx/ctrl/c4.log 2>&1 || exit 1
python3 $R/tx/case/join.py $R/tx/case/all6.blend c4.blend tc2.blend > $R/tx/case/all6.log 2>&1 &
bash $R/tx/mnt/tf.sh; wait
