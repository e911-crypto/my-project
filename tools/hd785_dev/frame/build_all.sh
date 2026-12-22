#!/bin/bash
# build_all.sh <папка результата> — рама v3 целиком: сборка, масса и зазоры, таблица отклонений, наложения на листы, глиняный кадр.
# Нужен python с bpy, numpy, scipy, scikit-image, Pillow (PYTHONPATH). Память: сборка до 2,6 ГБ, около 6 минут; остальное до 1,5 ГБ.
# Быстрый прогон всего сценария на грубой сетке отливок (не для сдачи): V3_GRID=1.7 ./build_all.sh /tmp/frame
set -e
H="$(cd "$(dirname "$0")" && pwd)"; O="${1:?папка результата}"; mkdir -p "$O"; export OMP_NUM_THREADS="${OMP_NUM_THREADS:-2}" PYTHONUNBUFFERED=1
python3 "$H/../../blender/hd785_frame_v3.py" build "$O/frame_v3.blend" | tee "$O/build.log"
python3 "$H/check_mass_gaps.py" "$O/frame_v3.blend" frame_v3 | tee "$O/check.log"
python3 "$H/deviations.py" "$O/frame_v3.blend" frame_v3 | tee "$O/deviations.log"
python3 "$H/overlay.py" "$O/frame_v3.blend" frame_v3 "$O/v3_" | tee "$O/overlay.log"
python3 "$H/clay.py" "$O/frame_v3.blend" "$O/v3_clay"
