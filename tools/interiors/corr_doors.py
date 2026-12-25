"""Створки коридоров городка для rm_check: python3 corr_doors.py <папка моделей зданий> <папка вывода> — створки room_*_doors.glb на своих местах вдоль коридора + выходные двери."""
import sys, json, struct, math
B, O = sys.argv[1:3]; ROOMS = ["wc_m", "shower_m", "shower_m", "wc_m", "wc_f", "shower_f", "laundry"]
def rd(p): d = open(p, "rb").read(); n = struct.unpack("<I", d[12:16])[0]; return json.loads(d[20:20 + n]), d[28 + n:]
def wr(p, j, b): t = json.dumps(j, ensure_ascii=False).encode(); t += b" " * (-len(t) % 4); b += b"\0" * (-len(b) % 4); open(p, "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(t) + len(b)) + struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(b), b"BIN\0") + b)
def put(j, src, xf, nm, only=None):
    """xf — (x, z, угол) модуля; угол вокруг вертикали."""
    x, z, a = xf; c, s = math.cos(a), math.sin(a)
    for n in src: t = n.get("translation", [0, 0, 0]); j["nodes"].append(dict(name=nm + n["name"], mesh=n["mesh"], translation=[x + t[0] * c + t[2] * s, t[1], z - t[0] * s + t[2] * c], rotation=[0, math.sin(a / 2), 0, math.cos(a / 2)]))
for nm, n in (("wing", 22), ("block", 5)):
    j, b = rd(B + "/room_living_doors.glb"); src = [q for q in j["nodes"] if "mesh" in q]; j["nodes"] = []; h = n * 1.22
    for i in range(n):
        for s in (-1, 1): put(j, src, (s * 4.25, -h + (i + .5) * 2.44, math.pi if s < 0 else 0.0), "%d%s_" % (i, "з" if s < 0 else "в"))
    wr(O + "/%s_doors.glb" % nm, j, b)
j, b = rd(B + "/room_living_doors.glb"); src = [q for q in j["nodes"] if "mesh" in q]; j["nodes"] = []      # у санитарных модулей входная створка той же ширины и на том же месте
for i in range(28): put(j, src, (-34.16 + (i + .5) * 2.44, -4.25, math.pi / 2), "%d_" % i)
wr(O + "/bar_doors.glb", j, b); print("готово")
