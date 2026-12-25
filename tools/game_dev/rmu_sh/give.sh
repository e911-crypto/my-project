# give.sh <часть> <game> — перенос готовой части в копию игры: модели, сцена, атлас, картинки сканов (через временный файл); уже имеющиеся одинаковые файлы не трогает. Дальше — ed_*.py и --import
S=@S@; n=$1; D=$2; G=$S/rmu48/game; k=0
c() { [ -f "$G/$1" ] || { echo "НЕТ $1"; return; }; cmp -s "$G/$1" "$D/$1" && return; mkdir -p "$(dirname "$D/$1")"; cp "$G/$1" "$D/$1.tmp" && mv "$D/$1.tmp" "$D/$1"; k=$((k+1)); echo "$1"; }
B=assets/models/buildings; for f in $n.glb $n.glb.import $n.glb.parts.json $n""_doors.glb $n""_doors.glb.import; do [ -f $G/$B/$f ] && c $B/$f; done; c assets/rooms/$n.scn
[ $n = store_in ] && for f in stock.glb stock.glb.import stock.json stock_stock.jpg stock_stock.jpg.import; do c assets/models/props/$f; done
for f in $(python3 -I -c "
import json,re; t=open('$S/rmu48/room/$n/pack/$n.json').read(); print('\n'.join(sorted(set(re.findall(r'res://([^\"]+)', t)))))"); do [ -f "$D/$f" ] || { c "$f"; c "$f.import"; }; done; echo "перенесено файлов: $k"
