#!/bin/bash
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd); W=${HD785_WORK:?рабочая папка: export HD785_WORK=…}; EL=${HD785_EL:-$W/el}
# фото изготовителя по номеру детали: до 10 кадров
cd $EL/photo
for pn in "$@"; do n=0
 for i in 01 02 03 04 05 06 07 08 09 10; do
  c=$(curl -s -m 25 -o ${pn}_$i.jpg -w "%{http_code}" "https://s7d9.scene7.com/is/image/komatsu/${pn}_PB-JPG-$i?wid=1000&hei=1000&fmt=jpg")
  if [ "$c" != 200 ]; then rm -f ${pn}_$i.jpg; [ $i = 01 ] && break; [ $i = 02 ] && break; else n=$((n+1)); fi
 done; echo $pn $n; done
