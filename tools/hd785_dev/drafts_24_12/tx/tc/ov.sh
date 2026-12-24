#!/bin/bash
# ov.sh <файл.blend> [глубина] [пропуск] — пересечения внутри узла
BLEND=$1 A=tc B=tc SKIP=${3:-ZZZ} DEPTH=${2:-0.3} NP=${NP:-400} python3 /home/user/my-project/tools/blender/qa/overlap.py
