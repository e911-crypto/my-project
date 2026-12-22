# Передняя подвеска, руль, передние опоры — сборка и проверки (22.12.2026)
Рабочая папка — переменная `WORK` (по умолчанию `./front_work`), для bpy нужен `PYTHONPATH` с bpy_site, mp_site, sk_site. Размеры — `docs/measure/front_on_frame_v3.md`.

```
python3 tools/hd785_dev/front/build.py susp|steer|sup|steps|pipes      # 5…80 с каждая → $WORK/f_*.blend
python3 tools/blender/hd785_frame_v3.py build $WORK/frame_v3.blend      # рама
python3 tools/hd785_dev/front/env.py <show.blend>                      # соседи: колёса, тормоза, двигатель снизу, охлаждение → $WORK/env.blend
python3 tools/hd785_dev/front/comb.py $WORK/c2.blend $WORK/f_susp.blend:suspension_front $WORK/f_steer.blend:steer_mounts,steer $WORK/f_steps.blend:arm_steps \
    $WORK/f_sup.blend:front_support $WORK/f_pipes.blend:front_pipes $WORK/frame_v3.blend $WORK/env.blend:front_brakes_L,front_brakes_R,wheels,blk,power_shafts,cooling
BLEND=$WORK/c2.blend A=suspension_front,steer_mounts,steer B=frame DEPTH=0.4 python3 tools/blender/qa/overlap.py     # пересечения на месте
BLEND=$WORK/c2.blend python3 tools/blender/qa/steer_sweep.py             # ход −30,7…+41°, таблица зазоров
python3 tools/hd785_dev/front/where.py $WORK/c2.blend '^lever×^arm'      # где касание
python3 tools/hd785_dev/front/shot.py <blend> <префикс> '{"вид": [[камера], [цель], масштаб_орто|0, Ш, В]}' '<regex>' 12        # светлая серая модель
```
