#!/bin/bash
# Растры листов для замера места двигателя. Запуск из пустой рабочей папки: bash <repo>/tools/hd785_dev/tc/engine_pose/sheets.sh
R="$(cd "$(dirname "$0")/../../../.." && pwd)"; D="$R/docs/reference/hd785_manual"
pdftoppm -r 300 -f 92 -l 92 -gray -png "$D/HD785-7_shop_manual.pdf" s                      # s-0092: 9JY03181
pdftoppm -r 300 -f 208 -l 208 -gray -png "$D/HD785-7_shop_manual.pdf" s                    # s-0208: 9JY03222
pdftoppm -r 600 -f 26 -l 26 -gray -png "$D/HD785-7_field_assembly_GEN00119-01.pdf" c       # c-026: CAD голой машины
pdfimages -f 133 -l 133 -png "$D/HD785-7_field_assembly_GEN00119-01.pdf" i133              # i133-002: вид сзади, исходный растр
