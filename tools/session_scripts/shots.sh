#!/bin/bash
cd /home/user/my-project/game
G=/tmp/Godot_v4.4.1-stable_linux.x86_64; O=/home/user/my-project/shots/world
shot(){ timeout 700 xvfb-run -a $G --path . --rendering-driver vulkan --rendering-method forward_plus --resolution 1920x1080 -- --shot=$O/$1.png --newgame --camxyz=$2 --hour=12 --sim=0 --wait=8 >/dev/null 2>&1; echo "$1 готов"; }
shot birch 262,g6,236,285,g3.5,214
shot azs 78,g9,-16,55,g2.5,10
shot rmu 140,g4.5,80,140,g3,98
shot rmu_office 141,g2.6,97,150,g1.4,105
shot wash_tyre 175,g9,24,175,g2,44
shot birch2 281,g2.2,228,292,g4.5,244
shot birch3 286,g3,176,274,g2.5,196
shot rmu_office 142.5,g2.4,99.5,150.5,g1.3,105
shot wash 200,g6,24,190,g3.5,42
shot tyre 152,g5,29,160,g1.8,44
shot sklad 180,g4.2,86,180,g2.2,100
