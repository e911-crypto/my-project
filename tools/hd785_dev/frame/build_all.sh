#!/bin/bash
# build_all.sh <папка результата> — рама v3 целиком: сборка, масса и зазоры, таблица отклонений, наложения на листы, глиняный кадр.
# Нужен python с bpy, numpy, scipy, scikit-image, Pillow (PYTHONPATH). Память: сборка до 2,6 ГБ, около 6 минут; остальное до 1,5 ГБ.
# Быстрый прогон всего сценария на грубой сетке отливок (не для сдачи): V3_GRID=1.7 ./build_all.sh /tmp/frame
set -eo pipefail
H="$(cd "$(dirname "$0")" && pwd)"; O="${1:?папка результата}"; mkdir -p "$O"; export OMP_NUM_THREADS="${OMP_NUM_THREADS:-2}" PYTHONUNBUFFERED=1
export V3_CACHE="$O/cast"; printf "%s\n" tower_L tower_R belly tail fork | xargs -P 3 -I{} python3 "$H/../../blender/hd785_frame_v3.py" cast {} | tee "$O/cast.log"      # отливки — параллельно
python3 "$H/../../blender/hd785_frame_v3.py" build "$O/frame_v3.blend" | tee "$O/build.log"
python3 "$H/check_mass_gaps.py" "$O/frame_v3.blend" frame_v3 > "$O/check.log" 2>&1 & A=$!
python3 "$H/deviations.py" "$O/frame_v3.blend" frame_v3 > "$O/deviations.log" 2>&1 & B=$!
python3 "$H/overlay.py" "$O/frame_v3.blend" frame_v3 "$O/v3_" > "$O/overlay.log" 2>&1 & C=$!
python3 "$H/clay.py" "$O/frame_v3.blend" "$O/v3_clay" > "$O/clay.log" 2>&1 & K=$!
r=0; for p in $A $B $C $K; do wait $p || r=1; done; cat "$O/check.log" "$O/deviations.log" "$O/overlay.log" "$O/clay.log"; exit $r
