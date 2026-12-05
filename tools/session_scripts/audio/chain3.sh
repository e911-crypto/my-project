#!/bin/bash
# звук: запись мастер-шины в WAV в разных местах (карьер у экскаватора, РМУ днём, столовая в обед, степь с ветром)
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad

cd /home/user/my-project/game
G="/tmp/Godot_v4.4.1-stable_linux.x86_64 --path . --rendering-driver vulkan --rendering-method forward_plus --resolution 480x270 --"
rec() { local name=$1; shift; timeout 900 xvfb-run -a $G --shot=none --newgame --nophotos --speed=1 --fastsim --audiorec=$S/audio/$name.wav --audiodelay=8 --audiosec=15 "$@" > $S/audio/$name.log 2>&1; echo "$name: код $? $(grep -a 'ЗВУК: сохранено\|ЗВУК: запись пуста' $S/audio/$name.log | tail -1)"; }
rec pit --hour=10 --until_h=0.012 --camxyz=-470,g12,-120,-500,g2,-139
rec rmu --hour=10 --until_h=0.012 --camxyz=140,g3,90,140,g2,100
rec canteen --hour=12 --until_h=0.012 --fp=228,165,0
rec steppe --hour=10 --until_h=0.012 --wind=12 --camxyz=600,g2,600,620,g2,620
