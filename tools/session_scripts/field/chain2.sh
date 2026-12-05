#!/bin/bash
# после первой очереди: снимки интерфейса (обход ТБ, зарплата, развитие с постом №2 и жилым блоком), кабина HD785
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad

cd /home/user/my-project/game
G="/tmp/Godot_v4.4.1-stable_linux.x86_64 --path . --rendering-driver vulkan --rendering-method forward_plus --resolution 480x270 --"
one() { local name=$1; shift; timeout 2400 xvfb-run -a $G --shot=$S/field/$name.png --shotres=1920x1080 --newgame --nophotos --speed=50 --fastsim "$@" > $S/field/$name.log 2>&1; echo "$name: код $? $(grep -m1 'SCRIPT ERROR' $S/field/$name.log)"; }
one ui_tb --hour=9 --until_h=0.4 --tbaudit --tab=tb --camxyz=140,g40,40,170,g0,110
one ui_pay --hour=9 --until_h=0.15 --payday --tab=fin --camxyz=140,g40,40,170,g0,110
one ui_dev --hour=8 --until_h=0.6 --ore=60000 --invest=rmu_post,modules --investquick=4000 --tab=dev --camxyz=150,g30,40,180,g0,80
one post2 --hour=8 --until_h=1.2 --to=715,716 --watch=715,716 --ore=60000 --invest=rmu_post,modules --investquick=4000 --nohud --camxyz=160,g14,48,178,g2,72
one block --hour=8 --until_h=0.6 --ore=60000 --invest=rmu_post,modules --investquick=4000 --nohud --camxyz=330,g25,140,357,g2,175
one cab --hour=8 --until_h=0.03 --shotsat=8.005 --seatshow --nohud --camveh=715,4.6,4.6,4.6,2.2,4.0,3.2 --camfov=50
one ham_in --hour=21 --until_h=0.01 --hampose=wheel_in --nohud --camxyz=149.34,g1.36,105.44,149.22,g1.31,105.63 --camfov=40
one ham_run --hour=21 --until_h=0.01 --hampose=wheel_run --nohud --camxyz=149.34,g1.36,105.44,149.22,g1.31,105.63 --camfov=40
