#!/bin/bash
# единая очередь (строго по одному процессу: рендер занимает ~11 ГБ памяти)
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
cd /home/user/my-project/game
GG=/tmp/Godot_v4.4.1-stable_linux.x86_64
# без графики: застревание №715 и сохранение агрегатов (капремонт)
timeout 1500 $GG --headless --path . -- --shot=none --newgame --nophotos --hour=8 --until_h=1.2 --speed=50 --jamlog --printlog > $S/jam2.log 2>&1; echo "jam2: $(grep -ac 'ЗАСТРЯЛ' $S/jam2.log)"
timeout 1500 $GG --headless --path . -- --shot=none --newgame --nophotos --hour=8 --until_h=1.05 --speed=50 --overhaul=715 --printlog --saveexit > $S/compA.log 2>&1; echo "compA: $?"
timeout 2400 $GG --headless --path . -- --shot=none --fromsave --nophotos --until_h=3 --speed=50 --quick=200 --printlog > $S/compB.log 2>&1; echo "compB: $?"
rm -f $S/field/weld*.png; $S/field/run.sh weld 1.3 8.2,8.35,8.5,8.65,8.8,8.95,9.1 -470,g7,-246,-446,g1.2,-219 --weld=715:3 --watch=715,ZL50G-1,УАЗ-1,ПРМ,УАЗ-2
rm -f $S/field/to_*.png; $S/field/run.sh to 2.0 8.7,8.95,9.2,9.55,9.75,9.95 -412,g7,-246,-386,g1.2,-217 --to=715::field --watch=715,ПРМ,ZL50G-1
rm -f $S/field/vhms*.png; HOUR=8 $S/field/run.sh vhms 0.8 8.25,8.4,8.6 30,g8,30,40,g2,62 --vhms --evmax=4 --watch=УАЗ-1,УАЗ-2
rm -f $S/field/shift*.png; HOUR=7 $S/field/run.sh shift 1.3 7.55,7.75,7.95,8.15 30,g8,38,40,g2,62 --evshot=eo_walk,eo_climb,eo_exit --evmax=2 --watch=715,716
bash $S/field/chain2.sh
bash $S/audio/chain3.sh
bash $S/gfx/chain4.sh
