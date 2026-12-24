"""Копия сцены только для восьми стандартных кадров: python3 view_cull.py <вход.blend> <выход.blend>. Из копии убираются детали, которых не видно ни в одном из 8 видов photo_view (STD).
Буфер глубины по точкам на поверхностях (шаг ≈ 6 мм, пиксель 10 мм, допуск 50 мм): деталь остаётся, если хотя бы одна её точка не закрыта. Стекло не закрывает. Наружный вид не меняется. STD_FIT=1 — камеры по габариту (поднятый кузов).
Зачем: полная сцена (68 млн треугольников) не помещается в 15 ГБ при рендере (22.12.2026, три обрыва по памяти)."""
import os, sys, re, time, math
import bpy
import numpy as np
from mathutils import Vector
src, dst = sys.argv[-2:]; t0 = time.time(); bpy.ops.wm.open_mainfile(filepath=src); bpy.context.view_layer.update(); rng = np.random.default_rng(1)
PX, STEP, TOL = 0.010, 0.006, 0.05
C = {"front": ((0, -40, 2.55), (0, 0, 2.55), 9.6), "rear": ((0, 40, 2.55), (0, 0, 2.55), 9.6), "left": ((40, -.48, 2.55), (0, -.48, 2.55), 12.5), "right": ((-40, -.48, 2.55), (0, -.48, 2.55), 12.5),
     "q_front": ((13.5, -15.5, 6.2), (0, .2, 2.1)), "q_rear": ((-13.5, 16.5, 6.6), (0, .3, 2.1)), "top": ((0, -.48, 40), (0, -.48, 0), 12.5), "bottom": ((0, -.48, -40), (0, -.48, 0), 12.5)}   # камеры — как в photo_view.py
GL = re.compile(r"glass|lens|стекл|amber|clear", re.I)
obs = [o for o in bpy.data.objects if o.type == "MESH" and len(o.data.polygons)]; P, own, solid = [], [], []
if os.environ.get("STD_FIT"):                                                                  # поднятый кузов: те же камеры, что в photo_view.py при STD_FIT=1 — по рамке сцены
    B = np.array([(o.matrix_world @ Vector(q))[:] for o in obs for q in o.bound_box]); lo, hi = B.min(0), B.max(0); c, e = (lo + hi) / 2, hi - lo; k = max(e[1], e[2] * 1.3) / 10.3
    C.update({"front": ((c[0], -60, c[2]), (c[0], 0, c[2]), 0), "rear": ((c[0], 60, c[2]), (c[0], 0, c[2]), 0), "left": ((60, c[1], c[2]), (0, c[1], c[2]), 0), "right": ((-60, c[1], c[2]), (0, c[1], c[2]), 0),
              "top": ((c[0], c[1], 60), (c[0], c[1], 0), 0), "bottom": ((c[0], c[1], -60), (c[0], c[1], 0), 0)})
    for q in ("q_front", "q_rear"): p_, t_ = map(np.array, C[q]); t2 = np.array((t_[0], c[1], c[2] * 0.85)); C[q] = (tuple(t2 + (p_ - t_) * k), tuple(t2))
    print("рамка", lo.round(2), hi.round(2))
for i, o in enumerate(obs):
    me = o.data; me.calc_loop_triangles(); n = len(me.loop_triangles); T = np.empty(n * 3, np.int32); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3)
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); M = np.array(o.matrix_world, np.float32); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    a, b, c = v[T[:, 0]], v[T[:, 1]] - v[T[:, 0]], v[T[:, 2]] - v[T[:, 0]]; A = np.linalg.norm(np.cross(b, c), axis=1) / 2; s = float(A.sum()); N = int(min(s / STEP ** 2, 3e6)) + 60
    if s <= 0: continue
    k = np.searchsorted(np.cumsum(A), rng.random(N) * s).clip(0, n - 1); r1, r2 = np.sqrt(rng.random(N, np.float32)), rng.random(N, np.float32)
    P.append(a[k] + b[k] * (r1 * (1 - r2))[:, None] + c[k] * (r1 * r2)[:, None]); own.append(np.full(N, i, np.int32))
    mats = " ".join(m.name for m in me.materials if m) + " " + o.name; solid.append(np.full(N, not GL.search(mats), bool))
P, own, solid = np.concatenate(P), np.concatenate(own), np.concatenate(solid); print("деталей %d, точек %.1f млн, %.0f с" % (len(obs), len(P) / 1e6, time.time() - t0), flush=True)
seen = np.zeros(len(obs), np.int64)
for name, q in C.items():
    p0, tg = np.array(q[0], np.float32), np.array(q[1], np.float32); d = (tg - p0) / np.linalg.norm(tg - p0); up = np.array((0, 0, 1.0) if abs(d[2]) < .99 else (0, 1.0, 0)); rx = np.cross(d, up); rx /= np.linalg.norm(rx); uy = np.cross(rx, d)
    w = P - p0; z = w @ d.astype(np.float32); f = 1.0 if len(q) > 2 else np.linalg.norm(tg - p0) / z; u = ((w @ rx.astype(np.float32)) * f / PX).astype(np.int32) + 1000; v = ((w @ uy.astype(np.float32)) * f / PX).astype(np.int32) + 1000
    ok = (u >= 0) & (u < 2000) & (v >= 0) & (v < 2000); key = np.where(ok, u * 2000 + v, 0); Z = np.full(4000000, 1e9, np.float32); np.minimum.at(Z, key[ok & solid], z[ok & solid]); vis = ok & (z < Z[key] + TOL); seen += np.bincount(own[vis], minlength=len(obs))
    print("  %-8s видно деталей %d" % (name, len(np.unique(own[vis]))), flush=True)
kill = [o for i, o in enumerate(obs) if not seen[i]]; tr = lambda L: sum(len(o.data.loops) - 2 * len(o.data.polygons) for o in L) / 1e6
print("убрано закрытых %d (%.1f млн треуг.), осталось %d (%.1f млн)" % (len(kill), tr(kill), len(obs) - len(kill), tr(obs) - tr(kill)))
bpy.data.batch_remove(kill); bpy.data.batch_remove([m for m in bpy.data.meshes if not m.users]); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=dst); print("SAVED %.0f с" % (time.time() - t0))
