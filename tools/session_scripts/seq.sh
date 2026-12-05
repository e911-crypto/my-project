#!/bin/bash
# seqshot <каталог> <имя> <кадров> <аргументы…> — серия кадров и GIF (960 px)
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
G="/tmp/Godot_v4.4.1-stable_linux.x86_64 --path /home/user/my-project/game --rendering-driver vulkan --rendering-method forward_plus --resolution 1280x720 --"
seqshot() { local D=$1 name=$2 n=$3; shift 3; mkdir -p $D
  timeout 1500 xvfb-run -a $G --shot=$D/$name.png --seq=$n --seqdt=0.08 --newgame --nohud --nophotos --wait=12 "$@" > $D/$name.log 2>&1 &
  local pid=$!; for i in $(seq 1 360); do sleep 4; grep -q "Скриншот" $D/$name.log 2>/dev/null && { sleep 2; break; }; kill -0 $pid 2>/dev/null || break; done
  pkill -f "$D/$name.png"; wait $pid 2>/dev/null
  python3 -c "
import glob; from PIL import Image
fs=sorted(glob.glob('$D/${name}_*.png'))
if fs:
    ims=[Image.open(f).convert('RGB').resize((960,540)) for f in fs]
    ims[0].save('$D/$name.gif', save_all=True, append_images=ims[1:], duration=110, loop=0, optimize=True)
    print('$name: кадров', len(fs))
else: print('$name: НЕТ кадров')"; }
