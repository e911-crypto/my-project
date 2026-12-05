#!/bin/bash
# кадры снимает только один прогон за раз (рендер забирает ~8 ГБ памяти)
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
while pgrep -f "field/to.png" >/dev/null; do sleep 10; done
rm -f $S/field/weld*.png; $S/field/run.sh weld 1.3 8.2,8.35,8.5,8.65,8.8,8.95,9.1 -470,g7,-246,-446,g1.2,-219 --weld=715:3 --watch=715,ZL50G-1,УАЗ-1,ПРМ,УАЗ-2
rm -f $S/field/vhms*.png; HOUR=8 $S/field/run.sh vhms 0.8 8.25,8.4,8.6 30,g8,30,40,g2,62 --vhms --evmax=4 --watch=УАЗ-1,УАЗ-2
rm -f $S/field/shift*.png; HOUR=7 $S/field/run.sh shift 1.3 7.55,7.75,7.95,8.15 30,g8,38,40,g2,62 --evshot=eo_walk,eo_climb,eo_exit --evmax=2 --watch=715,716
