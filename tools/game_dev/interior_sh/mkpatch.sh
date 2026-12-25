# mkpatch.sh <папка в done> — патч кода относительно базы ($S/int48/base = состояние m48 после диспетчерской) и список своих файлов
. @S@/env.sh; cd $S/int48; O=$S/int48/done/$1; mkdir -p $O; rm -rf x/a x/b; mkdir -p x/a x/b
cp -a base/scripts base/shaders base/project.godot x/a/; cp -a game/scripts game/shaders game/project.godot x/b/
(cd x && diff -ruN -x "*.uid" a b) > $O/patch.diff; rm -rf x/a x/b
{ echo "# код: patch.diff (patch -p1 в корне игры)"; grep "^diff -ruN" $O/patch.diff | awk '{print $NF}' | sed 's#^b/##'; echo "# файлы: N новый, M заменить"; cd game; find assets/rooms assets/models/buildings -type f ! -name "*.glb.import" ! -name "*.jpg.import" | sort | while read f; do if [ ! -e $S/m48/game/$f ]; then echo "N $f"; elif [ ! $f -ef $S/m48/game/$f ] && ! cmp -s $f $S/m48/game/$f; then echo "M $f"; fi; done; } > $O/FILES.txt
patch --dry-run -f -p1 -d $S/m48/game < $O/patch.diff; wc -l $O/patch.diff; cat $O/FILES.txt
