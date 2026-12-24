#!/usr/bin/env bash
# Восстановить рабочую сцену самосвала HD785-7 от 24.12.2026 (22 297 деталей) из GitHub — побайтно ту же, что была в прежней сессии.
#
#   S=<папка черновиков сессии> bash tools/hd785_dev/restore_scene.sh
#
# Что делает: докачивает части сцены и мануал из Git LFS, ставит Python-пакеты (Blender как модуль и библиотеки проверок),
# склеивает части в $S/w520/show/show_v17.blend и сверяет контрольную сумму. Нужно ≈ 6 ГБ диска; для работы со сценой ≈ 16 ГБ памяти.
# Старые части assets_src/hd785_scene/part_*.blend — сцена от 22.12.2026, для продолжения не нужны (их собирает rebuild_from_git.sh).
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
S=${S:?укажите S=<папка черновиков>}
R="$S/w520"; mkdir -p "$R/show" "$R/cache" "$R/env" "$R/tx/hv" "$R/tx/dv"
git lfs install --local >/dev/null 2>&1 || true
F=assets_src/hd785_scene
git lfs pull --include="$F/full/*,$F/wip/hyd_hoist_valve.blend,$F/wip/hyd_tank_v18.blend,docs/reference/hd785_manual/*"
if [ -z "${ONLYSCENE:-}" ]; then
  PIP="python3 -m pip install -q --target"
  [ -d "$S/bpy_site/bpy" ] || $PIP "$S/bpy_site" bpy==5.3.1
  [ -d "$S/mp_site/PIL" ] || $PIP "$S/mp_site" numpy pillow
  [ -d "$S/sk_site/skimage" ] || $PIP "$S/sk_site" numpy scipy scikit-image shapely
  [ -d "$S/cv_site/cv2" ] || $PIP "$S/cv_site" opencv-python-headless
  [ -d "$S/fcl_site/fcl" ] || $PIP "$S/fcl_site" python-fcl
  [ -d "$R/sim/py/meshoptimizer" ] || $PIP "$R/sim/py" meshoptimizer==0.2.30a0
  [ -f "$S/cat/zdata.json" ] || { mkdir -p "$S/cat"; python3 tools/hd785_catalog/extract.py docs/reference/hd785_catalog/HD785-7_catalog.html "$S/cat"; }
fi
cat "$F"/full/show_v17.blend.?? > "$R/show/show_v17.blend"
want=$(cut -d' ' -f1 "$F/full/SHA256"); have=$(sha256sum "$R/show/show_v17.blend" | cut -d' ' -f1)
if [ "$want" != "$have" ]; then echo "НЕ СОВПАЛО: сцена скачана не полностью ($have)" >&2; exit 1; fi
cp "$F/full/names_v17.txt" "$R/show/"; cp "$F/wip/hyd_hoist_valve.blend" "$R/tx/hv/hv.blend"; cp "$F/wip/hyd_tank_v18.blend" "$R/tx/dv/tk.blend"
echo "СОВПАДАЕТ: $R/show/show_v17.blend — продолжать с раздела 5.24 docs/HD785_HANDOFF.md"
