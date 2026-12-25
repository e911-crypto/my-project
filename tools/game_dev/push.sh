cd /home/user/my-project; L=@S@/m48/log/push.txt; echo "начало $(date -u +%T)" > $L
for i in 1 2 3 4; do git push -u origin claude/niyara-scripts >> $L 2>&1; r=$?; echo "попытка $i rc $r $(date -u +%T)" >> $L; [ $r = 0 ] && break; sleep $((i*8)); done; echo КОНЕЦ >> $L
