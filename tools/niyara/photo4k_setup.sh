# Переход на фото ИИ 1 в 4K: sh work/photo4k_setup.sh путь/к/фото.(jpg|png)
# старое фото сохраняется как nw/photo_orig.jpg (маски — nw/seg_photo_orig_*); затем маски волос/кожи, чистка цветного брака, камера.
set -e; cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site
[ -f nw/photo_orig.jpg ] || { cp nw/photo.jpg nw/photo_orig.jpg; for k in hair skin prob; do cp nw/seg_photo_$k.npy nw/seg_photo_orig_$k.npy; done; }
python3 -I -c "from PIL import Image; import sys; im=Image.open(sys.argv[1]).convert('RGB'); print('новое фото', im.size); im.save(sys.argv[2], quality=97)" "$1" nw/photo.jpg
python3 work/seg.py nw/photo.jpg nw/seg_photo 3 > /dev/null 2>&1 || true
python3 -c "import numpy as np, sys; from PIL import Image; W,H=Image.open(\"nw/photo.jpg\").size; [np.save(\"nw/seg_photo_%s.npy\"%k, np.asarray(Image.fromarray(np.load(\"nw/seg_photo_%s.npy\"%k).astype(np.uint8)*255).resize((W,H),Image.BILINEAR))>127) for k in (\"hair\",\"skin\")]"
python3 work/photo_clean.py nw/photo.jpg nw/photo_clean.jpg
python3 work/cam_solve.py -- reom/_s1_0.blend nw/photo.jpg reom/cam_photo.json 2>&1 | grep камера
