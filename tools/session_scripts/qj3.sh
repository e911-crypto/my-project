#!/bin/bash
# переимпорт тел → прыжок, вид сзади: 24 кадра по 1/15 с (ровно цикл 1,6 с), рендер 1440×810 → GIF 960×540 (сглаживание)
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
cd /home/user/my-project/game
timeout 900 /tmp/Godot_v4.4.1-stable_linux.x86_64 --headless --path . --import > $S/imp.log 2>&1
echo "импорт: $(grep -cE 'ERROR' $S/imp.log) ошибок"
D=$S/anim8; name=jump_back
G="/tmp/Godot_v4.4.1-stable_linux.x86_64 --path /home/user/my-project/game --rendering-driver vulkan --rendering-method forward_plus --resolution 1440x810 --"
timeout 1800 xvfb-run -a $G --shot=$D/$name.png --seq=24 --seqfps=15 --newgame --nohud --nophotos --wait=12 \
  --nolabels --hour=12 --sim=1 --speed=1 --wind=4 --lineup=150,150 --lineupnames=персонаж,Еркабаев --lineuppose=jump --lineuprot=180 \
  --camxyz=150.425,g1.3,153.0,150.425,g1.12,150 > $D/$name.log 2>&1 &
pid=$!
for i in $(seq 1 450); do sleep 4; grep -q "Скриншот" $D/$name.log 2>/dev/null && { sleep 2; break; }; kill -0 $pid 2>/dev/null || break; done
pkill -f "$D/$name.png"; wait $pid 2>/dev/null
python3 -c "
import glob; from PIL import Image
fs=sorted(glob.glob('$D/${name}_*.png'))
ims=[Image.open(f).convert('RGB').resize((960,540), Image.LANCZOS) for f in fs]
if ims:
    ims[0].save('$D/$name.gif', save_all=True, append_images=ims[1:], duration=70, loop=0, optimize=True)
    ims[0].save('$D/${name}_slow.gif', save_all=True, append_images=ims[1:], duration=140, loop=0, optimize=True)
print('кадров', len(ims))"
echo "J: готово"
