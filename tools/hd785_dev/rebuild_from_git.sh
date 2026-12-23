#!/usr/bin/env bash
# Полная пересборка рабочих моделей HD785-7 только из репозитория GitHub — без облаков и без файлов прежней сессии
# (указание заказчика 22.12.2026: на другом аккаунте продолжать именно с GitHub).
#
#   S=<папка черновиков сессии> bash tools/hd785_dev/rebuild_from_git.sh
#
# Что делает (≈ 5–10 мин с готовым двигателем; ENGINE=build — ещё ≈ 15 мин):
#   1) части сцены и мануал из Git LFS (git lfs pull);
#   2) Python-пакеты: Blender как модуль (bpy 5.3.1), numpy, pillow, scipy, scikit-image — в $S/*_site (если ещё нет);
#   3) двигатель: часть 44_engine; только при ENGINE=build — build_engine.py → $S/engine9/eng.blend (≈ 12 мин), затем patch_chargeair.py (трубы наддува A1310-002002 и
#      выходы патрубков Ø103 — их нет в build_engine.py); проверка массы блока (пустой блок — ошибка 20.12.2026);
#   4) сцена самосвала: load_scene.py — двигатель + части assets_src/hd785_scene/part_*.blend → $S/show/show.blend;
#   5) сверка: снимок новой сцены против assets_src/hd785_scene/show_manifest.json (снимок сцены на момент коммита) —
#      «СОВПАДАЕТ» значит, что работа продолжается с той же модели, что была в прежней сессии.
# Эксплуатационная копия (по желанию, ≈ 10 мин): VIS=assets_src/hd785_scene/oper_vis.json
#   python3 tools/hd785_dev/show/make_operational.py $S/show/show.blend $S/show/show_oper.blend
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
S=${S:?укажите S=<папка черновиков>}
mkdir -p "$S/engine9" "$S/show"
git lfs install --local >/dev/null 2>&1 || true
git lfs pull
PY=python3
[ -d "$S/bpy_site/bpy" ] || $PY -m pip install -q --target "$S/bpy_site" bpy==5.3.1
[ -d "$S/mp_site/PIL" ] || $PY -m pip install -q --target "$S/mp_site" numpy pillow
[ -d "$S/sk_site/skimage" ] || $PY -m pip install -q --target "$S/sk_site" numpy scipy scikit-image shapely
export PYTHONPATH="$S/bpy_site:$S/mp_site:$S/sk_site"
ENG=-                                   # по умолчанию двигатель — готовая часть 44_engine из репозитория (22.12.2026)
if [ "${ENGINE:-part}" = build ]; then    # ENGINE=build — собрать двигатель модулями (после окончания переделки шага 199, docs/measure/eng_state.md)
echo "== двигатель: build_engine.py"
OUT="$S/engine9" $PY tools/hd785_dev/engine/build_engine.py > "$S/engine9/b.log" 2>&1
grep -q "^SAVED" "$S/engine9/b.log" || { echo "сборка двигателя не сохранилась — см. $S/engine9/b.log" >&2; exit 1; }
grep "^MASS" "$S/engine9/b.log" | grep -o "'cylinder_block': [0-9.]*" || true
echo "== двигатель: patch_chargeair.py"
$PY tools/hd785_dev/engine/patch_chargeair.py "$S/engine9/eng.blend" > "$S/engine9/ca.log" 2>&1
tail -3 "$S/engine9/ca.log"
ENG="$S/engine9/eng.blend"
fi
echo "== сцена: load_scene.py"
$PY tools/hd785_dev/show/load_scene.py "$ENG" "$S/show/show.blend" > "$S/show/load.log" 2>&1
grep -E "PARTS|ENGINE|ПРОВЕРКА|SAVED" "$S/show/load.log"
echo "== сверка со снимком сцены"
$PY tools/hd785_dev/show/scene_manifest.py "$S/show/show.blend" "$S/show/manifest.json" | tail -1
$PY tools/hd785_dev/show/scene_manifest_diff.py assets_src/hd785_scene/show_manifest.json "$S/show/manifest.json" | tail -25
