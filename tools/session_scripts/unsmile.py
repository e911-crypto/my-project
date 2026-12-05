import json, struct, glob, io, os, sys
import numpy as np, cv2
from PIL import Image
H = '/home/user/my-project/game/assets/heads'
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
FORCE = {'head_a', 'head_b'}          # сомкнутая улыбка без зубов

def load(f):
    b = open(f, 'rb').read(); l = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + l]); off = 20 + l
    bl = struct.unpack('<I', b[off:off + 4])[0]; bin_ = b[off + 8:off + 8 + bl]
    im = j['images'][0]; bv = j['bufferViews'][im['bufferView']]
    data = bin_[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]
    return j, bin_, im, data

def save(f, j, bin_, im, newdata):
    vi = im['bufferView']; views = j['bufferViews']
    out = bytearray(); newoff = {}
    for i, v in enumerate(views):
        d = newdata if i == vi else bin_[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
        while len(out) % 4: out.append(0)
        newoff[i] = len(out); out += d
        v['byteOffset'] = newoff[i]; v['byteLength'] = len(d)
    while len(out) % 4: out.append(0)
    j['buffers'][0]['byteLength'] = len(out)
    js = json.dumps(j, separators=(',', ':')).encode()
    while len(js) % 4: js += b' '
    total = 12 + 8 + len(js) + 8 + len(out)
    with open(f, 'wb') as fo:
        fo.write(struct.pack('<III', 0x46546C67, 2, total)); fo.write(struct.pack('<II', len(js), 0x4E4F534A)); fo.write(js)
        fo.write(struct.pack('<II', len(out), 0x004E4942)); fo.write(out)

def roi(img):
    h, w = img.shape[:2]; return int(w * 0.30), int(h * 0.62), int(w * 0.70), int(h * 0.76)

faces = {}
for f in sorted(glob.glob(H + '/*.glb')):
    n = os.path.basename(f)[:-4]
    if n.startswith('generic'): continue
    j, bin_, im, data = load(f)
    img = cv2.cvtColor(np.array(Image.open(io.BytesIO(data)).convert('RGB')), cv2.COLOR_RGB2BGR)
    x0, y0, x1, y1 = roi(img); r = img[y0:y1, x0:x1]
    hsv = cv2.cvtColor(r, cv2.COLOR_BGR2HSV)
    teeth = ((hsv[..., 2] > 170) & (hsv[..., 1] < 70)).mean()
    h, w = img.shape[:2]
    cheek = img[int(h * 0.55):int(h * 0.62), int(w * 0.2):int(w * 0.3)].reshape(-1, 3).mean(0)
    faces[n] = dict(f=f, j=j, bin=bin_, im=im, img=img, teeth=teeth, cheek=cheek)
smile = [n for n, d in faces.items() if d['teeth'] > 0.03 or n in FORCE]
neutral = [n for n, d in faces.items() if d['teeth'] < 0.008 and n not in FORCE and n.startswith('npc')]
print('улыбок:', len(smile), 'доноров:', len(neutral))
for n in smile:
    d = faces[n]; img = d['img']
    donor = min(neutral, key=lambda m: np.linalg.norm(faces[m]['cheek'] - d['cheek']))
    di = faces[donor]['img']
    h, w = img.shape[:2]
    # рот донора — в масштаб цели
    dh, dw = di.shape[:2]
    px0, py0, px1, py1 = 0.28, 0.6, 0.72, 0.78
    patch = di[int(dh * py0):int(dh * py1), int(dw * px0):int(dw * px1)]
    tw, th = int(w * (px1 - px0)), int(h * (py1 - py0))
    patch = cv2.resize(patch, (tw, th), interpolation=cv2.INTER_AREA)
    # тон кожи — под цель (по среднему)
    tgt = img[int(h * py0):int(h * py1), int(w * px0):int(w * px1)].astype(np.float32)
    patch = np.clip(patch.astype(np.float32) * (cv2.mean(tgt)[:3] / np.maximum(1, np.array(cv2.mean(patch.astype(np.float32))[:3]))), 0, 255).astype(np.uint8)
    mask = np.zeros((th, tw), np.uint8); cv2.ellipse(mask, (tw // 2, th // 2), (int(tw * 0.42), int(th * 0.4)), 0, 0, 360, 255, -1)
    center = (int(w * (px0 + px1) / 2), int(h * (py0 + py1) / 2))
    res = cv2.seamlessClone(patch, img, mask, center, cv2.NORMAL_CLONE)
    ok, enc = cv2.imencode('.jpg', res, [cv2.IMWRITE_JPEG_QUALITY, 92])
    save(d['f'], d['j'], d['bin'], d['im'], enc.tobytes())
    cv2.imwrite(os.path.join(OUT, n + '.jpg'), res[int(h * 0.5):int(h * 0.85), int(w * 0.2):int(w * 0.8)])
    print(n, 'донор', donor)
