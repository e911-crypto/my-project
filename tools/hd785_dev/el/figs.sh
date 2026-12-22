#!/bin/bash
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd); W=${HD785_WORK:?рабочая папка: export HD785_WORK=…}; EL=${HD785_EL:-$W/el}
# извлечь рисунки каталога и перевести в PNG
cd $ROOT
for id in "$@"; do
 [ -f $EL/fig_$id.png ] || { node tools/hd785_catalog/catimg.js $W/cat $id >/dev/null; python3 -c "
from PIL import Image; import glob
p=[f for f in glob.glob('$W/cat/fig_*$id*.pbm')]; print(p)
Image.open(p[0]).convert('L').save('$EL/fig_$id.png')"; }
done
