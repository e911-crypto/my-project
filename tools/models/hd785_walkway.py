"""Проход к двери кабины HD785 (модель hd785_chassis.glb): в исходной модели от площадки лестницы на бампере к двери кабины
не пройти — путь перекрывают перила перед кабиной, боковой проход вдоль двери шириной 0,39 м, стойка левого зеркала
и маячок — на уровне груди. Правка (детали находятся по точкам из hd785_chassis.glb.parts.json — вершины совпадают точно):
  - перило лестницы со стороны кабины укорочено до поручня у верха лестницы (выход с площадки вправо), поручни раздвинуты до 0,46 м;
  - перила перед кабиной укорочены до x 2,45 (проход к двери), угловые стойки убраны;
  - боковые перила отодвинуты наружу на 0,27 м (проход 0,65 м) и укорочены до z 3,63 — дальше ограждение новой площадки;
  - левое зеркало и маячок подняты на 0,95 м (над головой идущего по проходу).
Новая площадка перед кабиной и настил расширенного прохода с ограждением — в игре (haul_truck.gd, _walkway).
Применяется к исходной модели (повторный запуск не меняет файл — проверка по высоте зеркала). Запуск: python3 hd785_walkway.py <путь к hd785_chassis.glb>"""
import sys, json, struct
import numpy as np
from scipy.spatial import cKDTree

path = sys.argv[1]
b = open(path, "rb").read()
jl = struct.unpack_from("<I", b, 12)[0]
js = json.loads(b[20:20 + jl])
off = 20 + jl
bl = struct.unpack_from("<I", b, off)[0]
binb = bytearray(b[off + 8: off + 8 + bl])
node = js["nodes"][0]
shift = np.array(node.get("translation", [0, 0, 0]), np.float64)
parts_path = path + ".parts.json"
parts = json.load(open(parts_path))
byname = {e["name"]: e for e in parts}

def pts(name):
    return np.array(byname[name]["pts"], np.float64).reshape(-1, 3)

if pts("mirrors_arm.001")[:, 1].min() > 4.6:
    print("уже применено"); sys.exit(0)

RULES = []   # (имена деталей, функция над массивом точек в осях модели)
def rule(names, fn): RULES.append((names, fn))
rule(["stairs_rail.003"], lambda p: np.c_[p[:, 0] + 0.08, p[:, 1], np.maximum(p[:, 2], 4.86)])
rule(["stairs_rail.002"], lambda p: np.c_[p[:, 0] - 0.08, p[:, 1], p[:, 2]])   # поручни над площадкой раздвинуты: просвет 0,30 → 0,46 м (плечи, бёдра)
rule(["rails_run.008", "rails_run.009", "rails_toe.004"], lambda p: np.c_[np.minimum(p[:, 0], 2.45), p[:, 1], p[:, 2]])
rule(["rails_post.017", "rails_post.007"], lambda p: np.repeat(p.mean(0, keepdims=True), len(p), 0))
rule(["rails_run.002", "rails_run.003", "rails_toe.001"], lambda p: np.c_[p[:, 0] + 0.27, p[:, 1], np.minimum(p[:, 2], 3.63)])
rule(["rails_post.004", "rails_post.005", "rails_post.006", "rails_post.019"], lambda p: np.c_[p[:, 0] + 0.27, p[:, 1], p[:, 2]])
rule(["rails_run.010", "rails_run.011", "rails_toe.005"], lambda p: np.c_[np.where(p[:, 0] > 3.05, p[:, 0] + 0.27, p[:, 0]), p[:, 1], p[:, 2]])
rule(["mirrors_arm.001", "mirrors_head.001", "mirrors_glass.001", "cab_beacon"], lambda p: np.c_[p[:, 0], p[:, 1] + 0.95, p[:, 2]])

# все вершины сетки (в осях модели = вершина + сдвиг узла)
mesh = js["meshes"][node["mesh"]]
views = []
for pr in mesh["primitives"]:
    a = js["accessors"][pr["attributes"]["POSITION"]]
    bv = js["bufferViews"][a["bufferView"]]
    o = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    assert bv.get("byteStride", 12) == 12
    arr = np.frombuffer(bytes(binb[o:o + a["count"] * 12]), np.float32).reshape(-1, 3).astype(np.float64) + shift
    views.append((pr, a, o, arr))
P = np.concatenate([v[3] for v in views])
T = cKDTree(P)
newP = P.copy()
done = np.zeros(len(P), bool)
for names, fn in RULES:
    for nm in names:
        q = pts(nm)
        moved = fn(q.copy())
        idx_lists = T.query_ball_point(q, 2e-4)
        for k, ids in enumerate(idx_lists):
            for i in ids:
                if done[i]: continue
                newP[i] = moved[k]; done[i] = True
        byname[nm]["pts"] = [round(float(x), 4) for x in moved.ravel()]
print("изменено вершин:", int(done.sum()))
# запись обратно (по примитивам), границы accessor
k0 = 0
for pr, a, o, arr in views:
    n = len(arr)
    loc = (newP[k0:k0 + n] - shift).astype(np.float32)
    binb[o:o + n * 12] = loc.tobytes()
    a["min"] = [float(x) for x in loc.min(0)]; a["max"] = [float(x) for x in loc.max(0)]
    k0 += n
jb = json.dumps(js, separators=(",", ":")).encode()
jb += b" " * ((4 - len(jb) % 4) % 4)
out = struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(jb) + 8 + len(binb)) + struct.pack("<II", len(jb), 0x4E4F534A) + jb + struct.pack("<II", len(binb), 0x004E4942) + bytes(binb)
open(path, "wb").write(out)
json.dump(parts, open(parts_path, "w"), ensure_ascii=False)
print("сохранено", path)
