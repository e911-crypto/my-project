# окружение стендов гидравлики: HD785_WORK — рабочая папка (стенды, кадры, листы мануала), HD785_PYSITE — папки с пакетом bpy, если Blender не системный
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); export HD785_ROOT=$(cd "$HERE/../../.." && pwd); export HD785_WORK=${HD785_WORK:-$HD785_ROOT/../hd785_work}; mkdir -p "$HD785_WORK"
export PYTHONPATH=$HD785_PYSITE:$HD785_ROOT/tools/blender:$HERE
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
