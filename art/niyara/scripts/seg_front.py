"""Фото анфас (nw/photo.jpg): сегментатор selfie multiclass → reom/seg_front.npz: head (волосы|кожа, без одежды), hair, F (кожа лица), B (кожа шеи), cloth."""
import numpy as np, mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
from PIL import Image
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(base_options=mpt.BaseOptions(model_asset_path=S + "dl/selfie_mc.tflite"), output_confidence_masks=True, output_category_mask=True))
img = np.asarray(Image.open(S + "nw/photo.jpg").convert("RGB")); r = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(img)))
conf = np.stack([np.squeeze(m.numpy_view()) for m in r.confidence_masks], 0)
cloth = ndi.binary_opening(conf[4] > 0.5, iterations=3); hp = ((conf[1] + conf[2] + conf[3]) > 0.5) & ~cloth
head = hp & ~ndi.binary_dilation(cloth, iterations=4); lab, n = ndi.label(head); sz = ndi.sum(head, lab, range(1, n + 1)); head = ndi.binary_fill_holes(lab == 1 + np.argmax(sz))
skin = (conf[2] + conf[3]) > 0.5; F = ndi.binary_opening(skin & (conf[3] > conf[2]), iterations=2); B = ndi.binary_opening(skin & (conf[2] >= conf[3]), iterations=2)
np.savez_compressed(S + "reom/seg_front.npz", head=head, hair=conf[1] > 0.5, F=F, B=B, cloth=cloth)
o = img.astype(float); e = head ^ ndi.binary_erosion(head, iterations=2); o[e] = [0, 255, 0]; ef = F ^ ndi.binary_erosion(F, iterations=2); o[ef] = [0, 220, 255]
eh = (conf[1] > 0.5) ^ ndi.binary_erosion(conf[1] > 0.5, iterations=2); o[eh] = [255, 0, 255]
Image.fromarray(o.astype(np.uint8)).save(S + "chk/_seg_front.png"); print("голова %d px, волосы %d, лицо %d, шея %d, одежда %d" % (head.sum(), (conf[1] > 0.5).sum(), F.sum(), B.sum(), cloth.sum()))
