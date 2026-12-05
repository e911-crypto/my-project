#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
cd /home/user/my-project/game
for m in "spring 4" "summer 7" "autumn 10"; do
  set -- $m
  rm -f $S/season/$1_*.png
  timeout 1500 xvfb-run -a /tmp/Godot_v4.4.1-stable_linux.x86_64 --path . --rendering-driver vulkan --rendering-method forward_plus --resolution 1920x1080 -- --shot=$S/season/$1.png --newgame --nohud --nophotos --nolabels --month=$2 --day=15 --weather=clear --hour=11 --until_h=0.4 --speed=60 --fastsim --shotsat=11.33 --cam=-470,-70,-230,-30,24,560 > $S/season/$1.log 2>&1
  echo "$1: $(ls $S/season | grep "^$1_" | tr '\n' ' ') ошибок $(grep -c 'SCRIPT ERROR' $S/season/$1.log)"
done
