#!/bin/bash
# Кабина HD785-7: оболочка, салон, сверка с каталогом, касания, основные ходы. Запуск из любой папки: bash tools/hd785_dev/cab/check.sh [рабочая папка]
# Нужен модуль bpy в PYTHONPATH (или python из Blender). Пик памяти ≈ 1,2 ГБ. Файлы складываются в рабочую папку.
H="$(cd "$(dirname "$0")" && pwd)"; O="${1:-/tmp/hd785_cab}"; mkdir -p "$O"; cd "$O" || exit 1; export NORENDER=1
python3 "$H/mkshell.py" 2>&1 | grep "OPEN\|Error\|деталей"                                                   # shell.blend
python3 "$H/run.py" full.blend hd785_cab_interior:build_interior 2>&1 | grep "OPEN\|Error\|деталей"          # full.blend
python3 "$H/audit.py" full.blend 2>&1 | grep -v "Info\|Read" > audit.txt; tail -1 audit.txt                      # пропуски по группам каталога
for P in '{}' '{"cab_door_L":3,"cab_door_R":3}' '{"cab_door_L":85,"cab_door_R":85}' '{"cab_window_L":0.545,"cab_window_R":0.30}' '{"int_shift_lever":-35.09}' '{"int_seat_susp":0.04,"int_seat_height":0.03}' '{"int_seat_back":-27}' '{"int_console_lid":95}' '{"int_ac_door":45}'; do
  echo "== $P"; python3 "$H/clash.py" "$P" 2>&1 | grep "мм \|пар" | head -8
done
# сигналы: python3 tools/blender/hd785_cab_interior.py signals; кадр камерой фото панели: python3 shot.py full.blend a.png photo 1000 16 shell hide=cab_glass,cab_door_glass
