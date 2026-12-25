# inst.sh <game> — положить модели и атласы РМУ и склада в копию игры (через временный файл), без импорта
S=@S@; G=$1; B=$G/assets/models/buildings; X=$G/assets/rooms/tex; W=$S/rmu48; mkdir -p $G/assets/models/props
c() { cp "$1" "$2.tmp" && mv "$2.tmp" "$2"; }
for f in rmu_off.glb rmu_off.glb.parts.json rmu_off_doors.glb rmu_shop.glb rmu_shop.glb.parts.json store_in.glb store_in.glb.parts.json store_in_doors.glb; do [ -f $W/bld/$f ] && c $W/bld/$f $B/$f; done
c $W/bld/stock.glb $G/assets/models/props/stock.glb; c $W/bld/stock.json $G/assets/models/props/stock.json
c $W/room/signs/signs.png $X/signs_rmu.png; c $W/room/signs_store/signs.png $X/signs_store.png
for n in signs_rmu signs_store; do [ -f $X/$n.png.import ] || { printf '[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[deps]\n\nsource_file="res://assets/rooms/tex/%s.png"\n\n' $n; sed -n '/^\[params\]/,$p' $X/signs_dispatch.png.import; } > $X/$n.png.import; done
