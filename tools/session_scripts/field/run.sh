#!/bin/bash
# прогон с кадрами по ходу: run.sh <имя> <часы прогона> <часы кадров> <камера> <доп. аргументы...>
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
name=$1; hrs=$2; at=$3; cam=$4; shift 4
cd /home/user/my-project/game
timeout 3600 xvfb-run -a /tmp/Godot_v4.4.1-stable_linux.x86_64 --path . --rendering-driver vulkan --rendering-method forward_plus --resolution 480x270 -- \
  --shot=$S/field/$name.png --shotres=1920x1080 --newgame --nohud --nophotos --hour=${HOUR:-8} --until_h=$hrs --speed=50 --shotsat=$at --camfov=45 --camxyz=$cam --evshot=weld,wash,fieldto,vhms,eo_climb,eo_walk,eo_exit --evmax=2 --fastsim "$@" > $S/field/$name.log 2>&1
echo "$name: код $?"; grep -c "Кадр:" $S/field/$name.log; grep -m3 "SCRIPT ERROR" $S/field/$name.log
