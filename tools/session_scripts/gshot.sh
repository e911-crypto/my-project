# gshot <имя> <аргументы игры...> — снимок игры 1920×1080 в S/ph (экран xvfb больше окна — без искажений)
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
gshot() { local name=$1; shift; rm -f $S/ph/$name.png
  timeout 900 xvfb-run -a -s "-screen 0 2400x2400x24" /tmp/Godot_v4.4.1-stable_linux.x86_64 --path /home/user/my-project/game --rendering-driver vulkan --rendering-method forward_plus --resolution 1920x1080 -- \
    --shot=$S/ph/$name.png --newgame --nohud --nophotos --wait=12 --nolabels --hour=11 --month=9 --weather=clear --sim=2 --speed=1 --wind=0 "$@" > $S/ph/$name.log 2>&1 &
  local pid=$!; for i in $(seq 1 200); do sleep 4; grep -q "Скриншот" $S/ph/$name.log 2>/dev/null && { sleep 2; break; }; kill -0 $pid 2>/dev/null || break; done
  pkill -f "$S/ph/$name.png"; wait $pid 2>/dev/null; grep -m3 "SCRIPT ERROR" -A2 $S/ph/$name.log; echo "$name: $([ -f $S/ph/$name.png ] && echo ok || echo НЕТ)"; }
