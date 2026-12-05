import json, struct, sys
import numpy as np
from PIL import Image, ImageDraw
def load(path):
    b = open(path, "rb").read()
    jl, jt = struct.unpack_from("<II", b, 12); js = json.loads(b[20:20 + jl])
    off = 20 + jl; bl, bt = struct.unpack_from("<II", b, off); bin_ = b[off + 8: off + 8 + bl]
    return js, bin_
CT = {5126: ("f", 4), 5123: ("H", 2), 5125: ("I", 4), 5121: ("B", 1)}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
def acc(js, bin_, i):
    a = js["accessors"][i]; bv = js["bufferViews"][a["bufferView"]]
    fmt, sz = CT[a["componentType"]]; nc = NC[a["type"]]
    o = bv.get("byteOffset", 0) + a.get("byteOffset", 0); st = bv.get("byteStride", sz * nc)
    out = np.zeros((a["count"], nc), np.float64)
    for k in range(a["count"]):
        out[k] = struct.unpack_from("<" + fmt * nc, bin_, o + k * st)
    return out
path, tex, outp = sys.argv[1], sys.argv[2], sys.argv[3]
js, bin_ = load(path)
im = Image.open(tex).convert("RGBA"); W, H = im.size
bg = Image.new("RGBA", im.size, (90, 110, 90, 255)); bg.alpha_composite(im); img = bg.convert("RGB")
d = ImageDraw.Draw(img)
for m in js["meshes"]:
    for p in m["primitives"]:
        uv = acc(js, bin_, p["attributes"]["TEXCOORD_0"]); idx = acc(js, bin_, p["indices"]).astype(int).ravel()
        print(m.get("name"), "вершин", len(uv), "треуг", len(idx) // 3, "uv min", uv.min(0).round(3), "max", uv.max(0).round(3))
        for t in range(0, len(idx), 3):
            pts = [(uv[j][0] * W, uv[j][1] * H) for j in idx[t:t + 3]]
            d.polygon(pts, outline=(255, 40, 40))
img.resize((1024, 1024)).save(outp, quality=85)
