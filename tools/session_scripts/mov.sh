# mov <имя> <ширина>x<высота> <аргументы стенда...> — ролик 60 к/с: $S/an/<имя>.avi
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
mov() { local name=$1 res=$2; shift 2
  (cd /home/user/my-project/game && timeout 3000 xvfb-run -a -s "-screen 0 2400x2400x24" /tmp/Godot_v4.4.1-stable_linux.x86_64 --path . --rendering-driver vulkan --rendering-method forward_plus --resolution $res \
    --write-movie $S/an/$name.avi --fixed-fps 60 res://tests/figure_anim.tscn -- "$@" > $S/an/$name.log 2>&1)
  grep -E "SCRIPT ERROR|Parse Error" -A3 $S/an/$name.log | head -8; ls -la $S/an/$name.avi | awk '{print $5, $9}'; }
# sheet <имя> <t1 t2 ...> — раскадровка
sheet() { local name=$1; shift; local i=0; rm -f $S/an/_f_*.png
  for t in "$@"; do ffmpeg -loglevel error -y -ss $t -i $S/an/$name.avi -frames:v 1 $S/an/_f_$(printf %02d $i).png; i=$((i+1)); done
  ffmpeg -loglevel error -y -pattern_type glob -i "$S/an/_f_*.png" -vf "scale=-1:640,tile=${i}x1" -q:v 3 $S/an/${name}_sheet.jpg; }
