#!/bin/bash
# качество графики 0/1/2: один и тот же вид, время кадра
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad

cd /home/user/my-project/game
for q in 0 1 2; do
  timeout 900 xvfb-run -a /tmp/Godot_v4.4.1-stable_linux.x86_64 --path . --rendering-driver vulkan --rendering-method forward_plus --resolution 1920x1080 -- --shot=$S/gfx/q$q.png --newgame --nophotos --nohud --hour=11 --wait=8 --frametime --gfx=$q --camxyz=150,g18,40,175,g2,95 > $S/gfx/q$q.log 2>&1
  echo "q$q: код $? $(grep -a 'ВРЕМЯ КАДРА' $S/gfx/q$q.log)"
done
