"""Real-ESRGAN x4plus (RRDBNet, 23 блока) без torch: веса читаются из .pth безопасным разбором (только тензоры, без выполнения кода),
свёртки — numpy (im2col + BLAS), кадр режется на плитки с перекрытием. python esrgan_np.py in.png out.png [x0 y0 x1 y1]"""
import sys, os, io, zipfile, pickle, time, numpy as np
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"; PTH = S + "dl/esrgan/RealESRGAN_x4plus.pth"; E = lambda k, d: float(os.environ.get(k, d))
def load_pth(path):
    z = zipfile.ZipFile(path); root = z.namelist()[0].split("/")[0]
    DT = {"FloatStorage": np.float32, "HalfStorage": np.float16, "DoubleStorage": np.float64, "LongStorage": np.int64, "IntStorage": np.int32}
    class Stor:
        def __init__(s, dt, key): s.dt, s.key = dt, key
    def rebuild(storage, offset, size, stride, *rest):
        buf = np.frombuffer(z.read("%s/data/%s" % (root, storage.key)), dtype=storage.dt)
        if len(size) == 0: return buf[offset].copy()
        it = buf.itemsize; return np.lib.stride_tricks.as_strided(buf[offset:], shape=tuple(size), strides=tuple(st * it for st in stride)).copy()
    class U(pickle.Unpickler):
        def find_class(s, mod, name):
            if mod == "collections" and name == "OrderedDict": import collections; return collections.OrderedDict
            if mod == "torch._utils" and name == "_rebuild_tensor_v2": return rebuild
            if mod == "torch" and name in DT: return name
            raise pickle.UnpicklingError("запрещено: %s.%s" % (mod, name))           # ничего, кроме тензоров
        def persistent_load(s, pid):
            typ, st, key, loc, numel = pid; return Stor(DT[st if isinstance(st, str) else st], key)
    d = U(io.BytesIO(z.read(root + "/data.pkl"))).load()
    return d.get("params_ema", d.get("params", d))
Wt = {k: v.astype(np.float32) for k, v in load_pth(PTH).items()}
def conv(x, name, act=False):
    w = Wt[name + ".weight"]; b = Wt[name + ".bias"]; co, ci, kh, kw = w.shape; C, H, W = x.shape
    xp = np.pad(x, ((0, 0), (1, 1), (1, 1)), mode="constant")
    cols = np.concatenate([xp[:, i:i + H, j:j + W] for i in range(3) for j in range(3)], 0).reshape(9 * C, H * W)
    y = (w.transpose(0, 2, 3, 1).reshape(co, 9 * ci) @ cols).reshape(co, H, W) + b[:, None, None]
    return np.where(y > 0, y, 0.2 * y) if act else y
def rdb(x, p):
    x1 = conv(x, p + ".conv1", True); x2 = conv(np.concatenate([x, x1]), p + ".conv2", True); x3 = conv(np.concatenate([x, x1, x2]), p + ".conv3", True)
    x4 = conv(np.concatenate([x, x1, x2, x3]), p + ".conv4", True); x5 = conv(np.concatenate([x, x1, x2, x3, x4]), p + ".conv5")
    return x5 * 0.2 + x
def net(img):                                                                   # img: (3,H,W) 0..1 → (3,4H,4W)
    f = conv(img, "conv_first"); b = f
    for i in range(23):
        o = rdb(rdb(rdb(b, "body.%d.rdb1" % i), "body.%d.rdb2" % i), "body.%d.rdb3" % i); b = o * 0.2 + b
    f = f + conv(b, "conv_body")
    f = conv(f.repeat(2, 1).repeat(2, 2), "conv_up1", True); f = conv(f.repeat(2, 1).repeat(2, 2), "conv_up2", True)
    return conv(conv(f, "conv_hr", True), "conv_last")
if __name__ == "__main__":
    im = Image.open(sys.argv[1]).convert("RGB")
    if len(sys.argv) > 3: im = im.crop(tuple(int(v) for v in sys.argv[3:7]))
    A = np.asarray(im).astype(np.float32).transpose(2, 0, 1) / 255; _, H, W = A.shape
    T = int(E("TILE", 96)); P = int(E("PAD", 12)); out = np.zeros((3, 4 * H, 4 * W), np.float32); t0 = time.time(); n = 0
    ys = list(range(0, H, T)); xs = list(range(0, W, T)); tot = len(ys) * len(xs)
    for y0 in ys:
        for x0 in xs:
            y1, x1 = min(H, y0 + T), min(W, x0 + T); py0, px0 = max(0, y0 - P), max(0, x0 - P); py1, px1 = min(H, y1 + P), min(W, x1 + P)
            r = net(A[:, py0:py1, px0:px1])
            out[:, 4 * y0:4 * y1, 4 * x0:4 * x1] = r[:, 4 * (y0 - py0):4 * (y1 - py0), 4 * (x0 - px0):4 * (x1 - px0)]; n += 1
            if n == 1 or n % 10 == 0: print("плитка %d/%d, %.0f с" % (n, tot, time.time() - t0), flush=True)
    Image.fromarray((np.clip(out.transpose(1, 2, 0), 0, 1) * 255 + .5).astype(np.uint8)).save(sys.argv[2]); print("готово: %dx%d за %.0f с" % (4 * W, 4 * H, time.time() - t0))
