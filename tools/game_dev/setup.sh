#!/usr/bin/env bash
# Рабочее место для игры в новой сессии (Godot 4.8, программная графика) — всё ставится из репозитория и с GitHub.
#
#   S=<папка черновиков сессии> bash tools/game_dev/setup.sh
#
# Что делает:
#   1) сжатая подкачка в памяти (zram): без неё съёмка полного мира падает по памяти;
#   2) Godot 4.8 с GitHub (сверка контрольной суммы), xvfb и jemalloc, если их нет;
#   3) Python-пакеты в папки черновиков: Blender как модуль, numpy, pillow, scipy, scikit-image, OpenCV;
#   4) рабочая копия игры $S/m48/game (крупные ассеты — жёсткими ссылками) и рабочие сценарии $S/m48/*.sh;
#   5) импорт ресурсов (кэш .godot, 2,5 ГБ; в первый раз это десятки минут) и проверка, что все сценарии собираются.
# Повторный запуск безопасен: готовое пропускается. NOIMPORT=1 — без импорта, NOPY=1 — без Python-пакетов.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"; REPO=$PWD
S=${S:?укажите S=<папка черновиков>}; mkdir -p "$S"; S=$(cd "$S" && pwd); D=$REPO/tools/game_dev; W=$S/m48
mkdir -p "$W/log" "$W/pic" "$W/v" "$W/memx" "$S/show/mesta" "$S/ref/cel" "$S/w520" "$S/godot48"

echo "== 1. сжатая подкачка"
if [ -e /sys/block/zram0 ] && ! grep -q zram0 /proc/swaps; then
  { echo lz4 > /sys/block/zram0/comp_algorithm; echo 28G > /sys/block/zram0/disksize; echo 12600M > /sys/block/zram0/mem_limit
    mkswap /dev/zram0 > /dev/null; swapon -p 100 /dev/zram0; echo 0 > /proc/sys/vm/page-cluster; echo 100 > /proc/sys/vm/swappiness; } || echo "zram не включился — полный мир снимать нельзя, стенды работают"
fi; tail -n +2 /proc/swaps

echo "== 2. Godot 4.8"
G=$S/godot48/Godot_v4.8-stable_linux.x86_64
if [ ! -x "$G" ]; then
  curl -fsSL --retry 4 -o "$S/godot48/g.zip" https://github.com/godotengine/godot/releases/download/4.8-stable/Godot_v4.8-stable_linux.x86_64.zip
  python3 -I - "$S/godot48" <<'P'
import sys,zipfile,os
d=sys.argv[1]; z=zipfile.ZipFile(d+'/g.zip'); n='Godot_v4.8-stable_linux.x86_64'
open(d+'/'+n,'wb').write(z.read(n)); os.chmod(d+'/'+n,0o755); os.remove(d+'/g.zip')
P
fi
echo "282e94c68452b889e85f8ce42bc08ddc3bab8fce0633c567ddd4856c02e1942a  $G" | sha256sum -c -
command -v xvfb-run > /dev/null || apt-get install -y -q xvfb
[ -e /usr/lib/x86_64-linux-gnu/libjemalloc.so.2 ] || apt-get install -y -q libjemalloc2
[ -e /opt/lavapipe/lvp_icd.json ] || echo "ВНИМАНИЕ: нет /opt/lavapipe — указать свой программный Vulkan в VK_ICD_FILENAMES (пакет mesa-vulkan-drivers)"

echo "== 3. Python"
if [ -z "${NOPY:-}" ]; then
  PIP="python3 -m pip install -q --target"
  [ -d "$S/bpy_site/bpy" ] || $PIP "$S/bpy_site" bpy==5.3.1
  [ -d "$S/mp_site/PIL" ] || $PIP "$S/mp_site" numpy pillow
  [ -d "$S/sk_site/skimage" ] || $PIP "$S/sk_site" numpy scipy scikit-image shapely
  [ -d "$S/cv_site/cv2" ] || $PIP "$S/cv_site" opencv-python-headless
  [ -d "$S/fcl_site/fcl" ] || $PIP "$S/fcl_site" python-fcl
fi

echo "== 4. рабочая копия и сценарии"
cat > "$S/env.sh" <<P
# подключать ПЕРВЫМ: меняет текущую папку на репозиторий
cd $REPO; export S=$S; export R=\$S/w520
export PYTHONPATH=\$S/bpy_site:\$S/mp_site:\$S/sk_site:\$S/cv_site:\$PWD/tools/blender:\$PWD/tools/blender/qa:\$R/sim/py:\$S/fcl_site OMP_NUM_THREADS=2 HD785_CACHE=\$R/cache HD785_ENV=\$R/env
P
for f in "$D"/*.sh "$D"/*.py "$D"/*.gd "$D"/memx/*.py; do b=${f#"$D"/}; [ "$b" = setup.sh ] || sed "s|@S@|$S|g" "$f" > "$W/$b"; done
cp "$D"/states/* "$W/"; cp docs/reference/targets/*.jpg "$S/ref/cel/"
python3 - "$REPO/game" "$W/game" <<'P'
# крупные ассеты — жёсткой ссылкой (или копией, если другой диск), остальное — копией; уже лежащее не трогается
import os,sys,shutil
A,B=sys.argv[1:3]; n=l=0
for d,ds,fs in os.walk(A):
    ds[:]=[x for x in ds if x!='.godot']; r=os.path.relpath(d,A); os.makedirs(os.path.join(B,r),exist_ok=True)
    for f in fs:
        a=os.path.join(d,f); b=os.path.join(B,r,f)
        if os.path.exists(b): continue
        n+=1
        if os.path.getsize(a)>1e6 and r.startswith('assets'):
            try: os.link(a,b); l+=1; continue
            except OSError: pass
        shutil.copy2(a,b)
print('скопировано',n,'из них ссылками',l)
P

if [ -z "${NOIMPORT:-}" ]; then
  echo "== 5. импорт (в первый раз — долго) $(date -u +%T)"
  for i in 1 2; do bash "$W/imp.sh" "imp_setup$i" || true; tail -1 "$W/log/imp_setup$i.txt"; done
  echo "проверка сценариев $(date -u +%T)"; bash "$W/ldc.sh"
fi
echo "ГОТОВО $(date -u +%T): рабочая папка $W; что дальше — docs/SESSION_HANDOFF.md"
