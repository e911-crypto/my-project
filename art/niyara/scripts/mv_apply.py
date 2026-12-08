"""Текстура кожи головы: где есть снимки (покрытие mv_head_cov) — цвет со снимков, иначе прежняя. python mv_apply.py -- in.blend out.blend"""
import bpy, sys, numpy as np
from PIL import Image
from scipy import ndimage as ndi
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False)
im = bpy.data.images["head_merged_K.png.001"]; base = np.asarray(Image.open(S + "reom/head_merged_K.png").convert("RGB")).astype(float)
mv = np.asarray(Image.open(S + "reom/mv_head.png").convert("RGB").resize(base.shape[1::-1])).astype(float)
cv = np.asarray(Image.open(S + "reom/mv_head_cov.png").convert("L").resize(base.shape[1::-1])).astype(float) / 255
cv = ndi.gaussian_filter(np.clip((cv - 0.05) / 0.25, 0, 1), 3)[..., None]
# снять свет снимков: крупные перепады яркости (тени, блики) выровнять к ровному тону, мелкие детали (веснушки, поры) оставить
SG = 40; m_ = cv[..., 0]; Lm = mv.mean(2); num = ndi.gaussian_filter(Lm * m_, SG); den = ndi.gaussian_filter(m_, SG) + 1e-6; low = num / den
tgt = np.median(Lm[m_ > 0.5]); ratio = np.clip(tgt / np.maximum(low, 1), 0.75, 1.35); mv = np.clip(mv * ratio[..., None], 0, 255)
print("свет снимков выровнен: множитель %.2f…%.2f" % (ratio[m_ > 0.5].min(), ratio[m_ > 0.5].max()))
out = base * (1 - cv) + mv * cv; Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(S + "reom/head_merged_mv.png")
im.filepath = S + "reom/head_merged_mv.png"; im.reload(); print("покрытие снимками: %.1f%% текстуры" % (100 * (cv > 0.5).mean()))
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
