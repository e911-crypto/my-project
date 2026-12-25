"""Постель для жилых комнат: одеяла и подушки — расчёт ткани Blender (складки, свисание, отворот). python3 bed_sim.py <вывод.npz>
Оси результата: x — поперёк кровати (стена на −x), y — вверх (0 — верх матраса), z — вдоль (изголовье −z)."""
import bpy, sys, math, numpy as np, time
W, LN = 0.80, 1.90; out = sys.argv[1]; res = {}; t0 = time.time()
def clear(): bpy.ops.wm.read_factory_settings(use_empty=True)
def link(o): bpy.context.scene.collection.objects.link(o); return o
def box(n, x0, x1, y0, y1, z0, z1, bev=0.0):
    me = bpy.data.meshes.new(n); v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]; me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); o = link(bpy.data.objects.new(n, me))
    if bev: m = o.modifiers.new("b", 'BEVEL'); m.width = bev; m.segments = 4
    c = o.modifiers.new("c", 'COLLISION'); o.collision.thickness_outer = 0.006; o.collision.cloth_friction = 12; return o
def cloth(n, P, F, uv, frames, stiff=8.0, mass=0.35, shrink=0.0, press=None, self_=True, q=7):
    me = bpy.data.meshes.new(n); me.from_pydata(P.tolist(), [], F); l = me.uv_layers.new(name="U"); l.data.foreach_set("uv", np.asarray(uv)[[v for f in F for v in f]].astype('f4').ravel()); o = link(bpy.data.objects.new(n, me)); m = o.modifiers.new("cloth", 'CLOTH'); s = m.settings
    s.quality = q; s.mass = mass; s.tension_stiffness = s.compression_stiffness = stiff; s.shear_stiffness = stiff * 0.6; s.bending_stiffness = 0.25; s.air_damping = 1.5; s.shrink_min = shrink; m.collision_settings.distance_min = 0.006; m.collision_settings.use_self_collision = self_; m.collision_settings.self_distance_min = 0.007; m.collision_settings.collision_quality = 4
    if press is not None: s.use_pressure = True; s.uniform_pressure_force = press; s.pressure_factor = 1.0
    sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = frames; m.point_cache.frame_start = 1; m.point_cache.frame_end = frames
    for f in range(1, frames + 1): sc.frame_set(f)
    return o
def take(o, key, thick=0.0, tris=None, smooth=1, sub=0):
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); q = link(bpy.data.objects.new(key, me)); o.hide_viewport = True; bpy.context.view_layer.objects.active = q
    if smooth: m = q.modifiers.new("s", 'SMOOTH'); m.factor = 0.4; m.iterations = smooth
    if thick: m = q.modifiers.new("t", 'SOLIDIFY'); m.thickness = thick; m.offset = 1.0
    if sub: m = q.modifiers.new("u", 'SUBSURF'); m.levels = sub
    if tris: m = q.modifiers.new("tr", 'TRIANGULATE'); m = q.modifiers.new("d", 'DECIMATE'); dg = bpy.context.evaluated_depsgraph_get(); n = len(q.evaluated_get(dg).data.polygons); m.ratio = min(1.0, tris / max(n, 1))
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(q.evaluated_get(dg)); me.calc_loop_triangles(); nv = len(me.vertices); P = np.empty(nv * 3, 'f4'); me.vertices.foreach_get("co", P); N = np.empty(nv * 3, 'f4'); me.vertices.foreach_get("normal", N); P = P.reshape(-1, 3); N = N.reshape(-1, 3)
    T = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get("vertices", T); Lp = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get("loops", Lp); U = np.empty(len(me.loops) * 2, 'f4'); me.uv_layers.active.data.foreach_get("uv", U); UV = np.zeros((nv, 2), 'f4'); UV[T] = U.reshape(-1, 2)[Lp]
    T = T.reshape(-1, 3); Q = np.stack([P[:, 0], P[:, 2], -P[:, 1]], 1); M = np.stack([N[:, 0], N[:, 2], -N[:, 1]], 1)          # Blender (x, y, z) → (x, z, −y): поворот, обход граней сохраняется
    res[key + "_P"], res[key + "_N"], res[key + "_F"], res[key + "_U"] = Q, M, T, UV; print("%5.1f %s граней %d, x %.2f…%.2f, y %.3f…%.3f, z %.2f…%.2f" % (time.time() - t0, key, len(T), Q[:, 0].min(), Q[:, 0].max(), Q[:, 1].min(), Q[:, 1].max(), Q[:, 2].min(), Q[:, 2].max()), flush=True)
def bed():
    clear(); box("mat", -W / 2, W / 2, -LN / 2, LN / 2, -0.16, 0.0, 0.03); box("frame", -W / 2 - 0.005, W / 2 + 0.005, -LN / 2 - 0.03, LN / 2 + 0.03, -0.32, -0.16); box("foot", -W / 2 - 0.01, W / 2 + 0.01, -LN / 2 - 0.05, -LN / 2 - 0.012, -0.5, 0.08); box("wall", -W / 2 - 0.09, -W / 2 - 0.03, -1.3, 1.3, -0.6, 0.6)
def duvet(key, wid, ln, y0, fold=0.0, amp=0.012, seed=1, wave=0.0, frames=70, n=64, cx=0.03, yaw=0.0, col=1.0, thick=0.02, tris=7000):
    """Полотно wid × ln: ближний к ногам край — y0 (м от изножья, ось Blender y), отворот fold — подворот верхнего края назад."""
    bed(); r = np.random.default_rng(seed); nv = int(n * ln / wid); u = np.linspace(0, wid, n); v = np.linspace(0, ln, nv); U, Vv = np.meshgrid(u, v, indexing='ij'); L0 = ln - fold; Rf = 0.022
    y = np.where(Vv <= L0, Vv, np.where(Vv <= L0 + math.pi * Rf, L0 + Rf * np.sin((Vv - L0) / Rf), L0 - (Vv - L0 - math.pi * Rf))); z = np.where(Vv <= L0, 0.0, np.where(Vv <= L0 + math.pi * Rf, Rf - Rf * np.cos((Vv - L0) / Rf), 2 * Rf))
    h = sum(r.uniform(-1, 1) * np.sin(U * r.uniform(4, 22) + Vv * r.uniform(-14, 14) + r.uniform(0, 6)) for _ in range(9)) / 3
    x = (U - wid / 2) * col; X = x * math.cos(yaw) - (y - ln / 2) * math.sin(yaw); Y = x * math.sin(yaw) + (y - ln / 2) * math.cos(yaw); Z = 0.05 + z + amp * h + wave * np.abs(np.sin(U / wid * math.pi * 5 + Vv * 2.0 + 0.6 * h))
    P = np.stack([X + cx, Y - LN / 2 + y0 + ln / 2, Z], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(n - 1), np.arange(nv - 1), indexing='ij'); k = (i * nv + j).ravel(); F = np.stack([k, k + nv, k + nv + 1, k + 1], 1).tolist(); take(cloth(key, P, F, np.stack([U, Vv], -1).reshape(-1, 2), frames, shrink=-0.02), key, thick, tris)
def pillow(key, w, l, press, seed, dent=0.0, tris=3200, frames=45, n=34):
    clear(); box("mat", -0.6, 0.6, -0.6, 0.6, -0.1, 0.0); r = np.random.default_rng(seed); m = int(n * l / w); u = np.linspace(-w / 2, w / 2, n); v = np.linspace(-l / 2, l / 2, m); U, Vv = np.meshgrid(u, v, indexing='ij'); e = np.minimum(1 - np.abs(U) / (w / 2), 1 - np.abs(Vv) / (l / 2)); H = 0.012 + 0.03 * np.clip(e * 3, 0, 1) ** 0.5; ed = e <= 1e-9
    top = np.stack([U, Vv, 0.05 + H], -1).reshape(-1, 3); bot = np.stack([U, Vv, 0.05 - H * 0.9], -1).reshape(-1, 3); idx = np.arange(n * m).reshape(n, m); b2 = np.full((n, m), -1); P = top.tolist(); UV = np.stack([U, Vv], -1).reshape(-1, 2).tolist()
    for a in range(n):
        for b in range(m):
            if ed[a, b]: P[idx[a, b]][2] = 0.05; b2[a, b] = idx[a, b]
            else: b2[a, b] = len(P); P.append(bot[idx[a, b]].tolist()); UV.append([U[a, b], Vv[a, b]])
    F = [];
    for a in range(n - 1):
        for b in range(m - 1): F.append((idx[a, b], idx[a + 1, b], idx[a + 1, b + 1], idx[a, b + 1])); F.append((b2[a, b], b2[a, b + 1], b2[a + 1, b + 1], b2[a + 1, b]))
    F = [tuple(int(q) for q in f) for f in F]; P = np.array(P); P[:, 2] += r.uniform(-0.002, 0.002, len(P)); take(cloth(key, P, F, np.array(UV), frames, stiff=6.0, mass=0.3, press=press, self_=False, q=6), key, 0.0, tris, 1)
if __name__ == "__main__":
    pillow("pillow1", 0.48, 0.66, 3.2, 1); pillow("pillow2", 0.48, 0.66, 2.2, 2)
    duvet("made", 1.14, 1.62, 0.0, fold=0.24, amp=0.010, seed=3); duvet("made2", 1.14, 1.55, 0.02, fold=0.0, amp=0.016, seed=8)
    duvet("loose", 1.14, 1.60, 0.02, fold=0.42, amp=0.03, seed=5, wave=0.05, col=0.86, yaw=0.05, tris=9000)
    np.savez_compressed(out, **res); print("готово")
