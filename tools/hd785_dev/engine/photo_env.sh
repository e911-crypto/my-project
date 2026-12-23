#!/bin/bash
# Снимок цеха и фактуры для photo_real.py (Poly Haven, лицензия CC0). Запуск: bash photo_env.sh <папка>; затем HD785_ENV=<папка>.
set -e; D="$1"; mkdir -p "$D"; B=https://dl.polyhaven.org/file/ph-assets
curl -sS -o "$D/warehouse_8k.hdr" $B/HDRIs/hdr/8k/empty_warehouse_01_8k.hdr          # пустой цех без техники (просьба заказчика 23.12.2026); прежний autoshop_01 — с погрузчиками и машинами
curl -sS -o "$D/concrete_diffuse.jpg" https://dl.polyhaven.org/file/ph-assets/Textures/jpg/4k/concrete_floor_worn_001/concrete_floor_worn_001_diff_4k.jpg
curl -sS -o "$D/concrete_rough.jpg" https://dl.polyhaven.org/file/ph-assets/Textures/jpg/4k/concrete_floor_worn_001/concrete_floor_worn_001_rough_4k.jpg
curl -sS -o "$D/concrete_nor_gl.jpg" https://dl.polyhaven.org/file/ph-assets/Textures/jpg/4k/concrete_floor_worn_001/concrete_floor_worn_001_nor_gl_4k.jpg
curl -sS -o "$D/plywood_diffuse.jpg" https://dl.polyhaven.org/file/ph-assets/Textures/jpg/4k/plywood/plywood_diff_4k.jpg
curl -sS -o "$D/plywood_rough.jpg" https://dl.polyhaven.org/file/ph-assets/Textures/jpg/4k/plywood/plywood_rough_4k.jpg
curl -sS -o "$D/plywood_nor_gl.jpg" https://dl.polyhaven.org/file/ph-assets/Textures/jpg/4k/plywood/plywood_nor_gl_4k.jpg
