"""Дополнение игровой копии деталями, которые видны снаружи, но были отсеяны: python3 add_seen.py <show_vNN.blend> <game_lt.blend> [<выход.blend>]
Зачем (24.12.2026): образцы колёс и других узлов лежат в начале координат скрытыми, а view_cull.py считал их заслоняющими — снизу пропала задняя вилка карданного вала.
Кандидаты — детали полной сцены, которых нет в копии; заслоняют — детали копии. Точки по поверхности, буфер глубины с 38 направлений (кузов опущен). Без третьего аргумента — только список."""
import bpy, os, sys, re, time, collections
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
src, lt = sys.argv[1:3]; dst = sys.argv[3] if len(sys.argv) > 3 else None; t0 = time.time(); rng = np.random.default_rng(1); PX, STEP, TOL = 0.010, 0.012, 0.02
bpy.ops.wm.open_mainfile(filepath=lt); bpy.context.view_layer.update()
GRP = {o.name: (o.get("grp"), float(np.sign(o.matrix_world[0][3] + sum(c[0] for c in o.bound_box) / 8))) for o in bpy.data.objects if o.type == "MESH"}
FINE = re.compile(r"label|mark|letter|logo|plate_text|name_plate|plate_name|nameplate|_text|sticker|decal|@U0\d{3}-", re.I)
bpy.ops.wm.open_mainfile(filepath=src); bpy.context.view_layer.update(); skip = {o.name for c in bpy.data.collections if c.name == "cab_int" for o in c.objects}      # полная сцена открывается целиком: загрузка 12 тысяч деталей по именам — больше 3 минут
L = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and len(o.data.polygons)]; have = [o for o in L if o.name in GRP]; new = [o for o in L if o.name not in GRP and not FINE.search(o.name) and o.name not in skip]
W = {o.name: np.array(o.matrix_world, np.float32) for o in L}; print("в копии %d (в сцене %d), кандидатов %d, %.0f с" % (len(GRP), len(have), len(new), time.time() - t0), flush=True)
GL = re.compile(r"glass|lens|стекл|amber|clear", re.I); obs = have + new; P, own, solid = [], [], []
for i, o in enumerate(obs):
    me = o.data; me.calc_loop_triangles(); n = len(me.loop_triangles); T = np.empty(n * 3, np.int32); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); M = W[o.name]; v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    a, b, c = v[T[:, 0]], v[T[:, 1]] - v[T[:, 0]], v[T[:, 2]] - v[T[:, 0]]; A = np.linalg.norm(np.cross(b, c), axis=1) / 2; s = float(A.sum()); st = STEP * 0.6 if i < len(have) else STEP; N = int(min(s / st ** 2, 1.5e6)) + 40
    if s <= 0: continue
    k = np.searchsorted(np.cumsum(A), rng.random(N) * s).clip(0, n - 1); r1, r2 = np.sqrt(rng.random(N, np.float32)), rng.random(N, np.float32); P.append(a[k] + b[k] * (r1 * (1 - r2))[:, None] + c[k] * (r1 * r2)[:, None]); own.append(np.full(N, i, np.int32))
    solid.append(np.full(N, not GL.search(" ".join(m.name for m in me.materials if m) + " " + o.name), bool))
P, own, solid = np.concatenate(P), np.concatenate(own), np.concatenate(solid); print("точек %.1f млн, %.0f с" % (len(P) / 1e6, time.time() - t0), flush=True)
D = [(0, 0, 1.0), (0, 0, -1.0)] + [(np.cos(np.radians(e)) * np.sin(np.radians(a)), np.cos(np.radians(e)) * np.cos(np.radians(a)), np.sin(np.radians(e))) for e in (-50, -15, 5, 40) for a in range(0, 360, 40)]; seen = np.zeros(len(obs), np.int64)
for d in D:
    d = -np.array(d, np.float32); d /= np.linalg.norm(d); up = np.array((0, 0, 1.0) if abs(d[2]) < .99 else (0, 1.0, 0), np.float32); rx = np.cross(d, up).astype(np.float32); rx /= np.linalg.norm(rx); uy = np.cross(rx, d).astype(np.float32)
    z = P @ d; key = ((P @ rx) / PX + 1000).astype(np.int32).clip(0, 1999) * 2000 + ((P @ uy) / PX + 1000).astype(np.int32).clip(0, 1999); Z = np.full(4000000, 1e9, np.float32); np.minimum.at(Z, key[solid], z[solid]); vis = z < Z[key] + TOL; seen += np.bincount(own[vis], minlength=len(obs))
add = [(o, int(seen[i])) for i, o in enumerate(obs) if i >= len(have) and seen[i] >= 6]; code = lambda n: re.sub(r"\.\d{3}$", "", n).split("@")[-1]; vote = collections.defaultdict(collections.Counter); base = lambda n: n.split("@")[0]
for n, (g, x) in GRP.items(): vote[(code(n), base(n))][g] += 1; vote[code(n)][g] += 1; vote[code(n).split("-")[0]][g] += 1
out = []
for o, n in sorted(add, key=lambda t: -t[1]):
    k = [q for q in ((code(o.name), base(o.name)), code(o.name), code(o.name).split("-")[0]) if vote[q]]; g = vote[k[0]].most_common(1)[0][0] if k else "chassis"; out.append((o, g, n))
tr = sum(len(o.data.loops) - 2 * len(o.data.polygons) for o, g, n in out); print("видимых снаружи и пропущенных %d, треугольников %.2f млн, %.0f с" % (len(out), tr / 1e6, time.time() - t0)); print(collections.Counter(g for o, g, n in out))
for o, g, n in out[:60]: print("  %6d %-8s %-62s %d" % (n, g, o.name[:62], len(o.data.polygons)))
open(os.path.splitext(lt)[0] + "_add.txt", "w").write("\n".join("%s\t%s\t%d" % (o.name, g, n) for o, g, n in out))
