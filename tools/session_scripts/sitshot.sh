# sitshot <имя> <анимация> <вид> [доп. аргументы] — кадр сидячей позы на стенде (S/ph/<имя>.png)
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
sitshot() { local name=$1 anim=$2 view=$3; shift 3
  (cd /home/user/my-project/game && timeout 300 xvfb-run -a -s "-screen 0 2400x2400x24" /tmp/Godot_v4.4.1-stable_linux.x86_64 --path . --rendering-driver vulkan --rendering-method forward_plus --resolution 1280x1280 \
    res://tests/figure_anim.tscn -- --anim=$anim --view=$view --secs=99 --shot=$S/ph/$name.png --at=1.2 "$@" > $S/ph/$name.log 2>&1)
  grep -E "SCRIPT ERROR|Parse Error" -A3 $S/ph/$name.log | head -12; ls -la $S/ph/$name.png | awk '{print $5, $9}'; }
