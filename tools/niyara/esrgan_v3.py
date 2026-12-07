"""Real-ESRGAN realesr-general-x4v3 (SRVGGNetCompact, 32 свёртки, PReLU, pixel shuffle ×4) без torch; сила шумоподавления DN —
смешение весов general (DN) и general-wdn (1−DN), как в оригинале. python esrgan_v3.py in.png out.png [x0 y0 x1 y1]   env: DN (0..1)"""
import sys, os, time, numpy as np
from PIL import Image
sys.path.insert(0, "/tmp/claude-0/s/704453742176/scratchpad/work")
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d))
import importlib.util
spec = importlib.util.spec_from_file_location("enp", S + "work/esrgan_np.py"); src = open(S + "work/esrgan_np.py").read()
ns = {"__name__": "lib"}; exec(compile(src.split("Wt = {k:")[0], "esrgan_np", "exec"), ns); load_pth = ns["load_pth"]
dn = E("DN", 0.5); A_ = load_pth(S + "dl/esrgan/realesr-general-x4v3.pth"); B_ = load_pth(S + "dl/esrgan/realesr-general-wdn-x4v3.pth")
Wt = {k: (dn * A_[k].astype(np.float32) + (1 - dn) * B_[k].astype(np.float32)) for k in A_}
keys = sorted({int(k.split(".")[1]) for k in Wt}); 
def conv(x, i):
    w = Wt["body.%d.weight" % i]; b = Wt["body.%d.bias" % i]; co, ci, _, _ = w.shape; C, H, W = x.shape
    xp = np.pad(x, ((0, 0), (1, 1), (1, 1))); cols = np.concatenate([xp[:, a:a + H, c:c + W] for a in range(3) for c in range(3)], 0).reshape(9 * C, H * W)
    return (w.transpose(0, 2, 3, 1).reshape(co, 9 * ci) @ cols).reshape(co, H, W) + b[:, None, None]
def prelu(x, i): a = Wt["body.%d.weight" % i].reshape(-1, 1, 1); return np.where(x > 0, x, a * x)
def net(img):
    x = img
    for i in keys:
        if "body.%d.bias" % i in Wt: x = conv(x, i)
        else: x = prelu(x, i)
    C, H, W = x.shape; r = 4; x = x.reshape(3, r, r, H, W).transpose(0, 3, 1, 4, 2).reshape(3, H * r, W * r)
    return x + img.repeat(4, 1).repeat(4, 2)
im = Image.open(sys.argv[1]).convert("RGB")
if len(sys.argv) > 3: im = im.crop(tuple(int(v) for v in sys.argv[3:7]))
A = np.asarray(im).astype(np.float32).transpose(2, 0, 1) / 255; _, H, W = A.shape; T = int(E("TILE", 160)); P = int(E("PAD", 10)); out = np.zeros((3, 4 * H, 4 * W), np.float32); t0 = time.time()
for y0 in range(0, H, T):
    for x0 in range(0, W, T):
        y1, x1 = min(H, y0 + T), min(W, x0 + T); py0, px0 = max(0, y0 - P), max(0, x0 - P); py1, px1 = min(H, y1 + P), min(W, x1 + P)
        r_ = net(A[:, py0:py1, px0:px1]); out[:, 4 * y0:4 * y1, 4 * x0:4 * x1] = r_[:, 4 * (y0 - py0):4 * (y1 - py0), 4 * (x0 - px0):4 * (x1 - px0)]
Image.fromarray((np.clip(out.transpose(1, 2, 0), 0, 1) * 255 + .5).astype(np.uint8)).save(sys.argv[2]); print("готово %dx%d за %.0f с (DN %.2f)" % (4 * W, 4 * H, time.time() - t0, dn))
