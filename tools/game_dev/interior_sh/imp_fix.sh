# imp_fix.sh — перед импортом: настройки импорта как в рабочей копии m48 (у текстур сканов включены mipmaps), свои файлы, без записи по жёстким ссылкам
. @S@/env.sh; G=$S/int48/game; M=$S/m48/game; T=$M/assets/rooms/scan/sofa_02_0_n.jpg.import; n=0; k=0
for f in $G/assets/rooms/scan/*.jpg; do b=$(basename $f); i=$f.import; m=$M/assets/rooms/scan/$b.import
 if [ -e $m ]; then cmp -s $m $i || { cp $m $i.tmp; mv $i.tmp $i; rm -f $G/.godot/imported/$b-*; n=$((n+1)); }
 elif ! grep -q "mipmaps/generate=true" $i 2>/dev/null; then { printf '[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[deps]\n\nsource_file="res://assets/rooms/scan/%s"\n\n' $b; sed -n '/^\[params\]/,$p' $T; } > $i.tmp; mv $i.tmp $i; rm -f $G/.godot/imported/$b-*; k=$((k+1)); fi; done
echo "настройки взяты из m48: $n, созданы новые: $k"
