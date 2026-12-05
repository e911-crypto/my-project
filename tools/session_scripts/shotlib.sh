# shot <каталог> <имя> <аргументы игры...> — снимок 1920×1080; процесс закрывается сразу после сохранения кадра
G="/tmp/Godot_v4.4.1-stable_linux.x86_64 --path /home/user/my-project/game --rendering-driver vulkan --rendering-method forward_plus --resolution 1920x1080 --"
shot() { local D=$1 name=$2; shift 2; mkdir -p $D; [ -f $D/$name.png ] && { echo "$name: уже есть"; return; }
  timeout 600 xvfb-run -a $G --shot=$D/$name.png --newgame --nohud --nophotos --wait=12 "$@" > $D/$name.log 2>&1 &
  local pid=$!; for i in $(seq 1 120); do sleep 4; grep -q "Скриншот" $D/$name.log 2>/dev/null && { sleep 2; break; }; kill -0 $pid 2>/dev/null || break; done
  pkill -f "$D/$name.png"; wait $pid 2>/dev/null; grep -m1 "SCRIPT ERROR" $D/$name.log; echo "$name: $([ -f $D/$name.png ] && echo ok || echo НЕТ)"; }
