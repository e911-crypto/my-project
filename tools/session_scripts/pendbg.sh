# pendbg — числа хвата ручки (кадр-пустышка, чтобы стенд завершился)
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
cd /home/user/my-project/game && timeout 120 xvfb-run -a -s "-screen 0 2400x2400x24" /tmp/Godot_v4.4.1-stable_linux.x86_64 --path . --rendering-driver vulkan --rendering-method forward_plus --resolution 320x320 res://tests/figure_anim.tscn -- --anim=sit_sign --view=hand --secs=99 --shot=$S/ph/_dbg.png --at=0.3 --ikdbg=1 --pendbg=1 2>&1 | grep -E "SCRIPT ERROR|Parse Error|ручка|thumb|index|middle|ring|pinky|рука|КОНТАКТ|палец" | grep -v "_L"
