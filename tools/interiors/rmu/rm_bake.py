"""Расчёт света помещения (Cycles) и выгрузка для игры.
python3 rm_bake.py <модуль комнаты> <сканы> <signs.json> <папка вывода> [--res 2048] [--tex 64] [--vert 48] [--stage geo|bake|all]
Крупные плоские грани (от 0,02 м²) получают развёртку карты света, мелкие — свет в вершинах. Две независимые величины:
«эл» — потолочные светильники яркостью 1, «небо» — небосвод яркостью 1 (земля за окном 0,3). В игре обе складываются с нужной силой."""
import sys, os, json, math, time, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
A = sys.argv[1:]; opt = lambda k, d: type(d)(A[A.index(k) + 1]) if k in A else d
MOD, PH, SJ, OUT = A[:4]; RES, STEX, SV, STAGE = opt("--res", 2048), opt("--tex", 64), opt("--vert", 48), opt("--stage", "all"); os.makedirs(OUT, exist_ok=True); t0 = time.time(); say = lambda *a: print("%6.1f" % (time.time() - t0), *a, flush=True)
import rlib, rm_mats; C = importlib.import_module(MOD)
lin = lambda c: tuple((v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c)
def avg(k):
    if k.startswith("scan_"): s = rm_mats.SCAN.get(k[5:], {}); return s.get("avg", (0.25, 0.2, 0.13))
    m = rm_mats.MATS[k]; a = rm_mats.AVG.get(m.get("d"), 1.0); a = a if isinstance(a, tuple) else (a,) * 3; return tuple(min(0.92, x * y) for x, y in zip(lin(m["c"]), a))
DEC = dict(yellow_onion=0.10, sweet_potato=0.22, food_apple_01=0.09, plastic_crate_02=0.55, cardboard_box_01=0.12, wicker_basket_01=0.42, plastic_container=0.6, SchoolChair_01=0.62, potted_plant_02=0.6, wooden_cutting_board=0.4, dining_chair_02=0.3, binder_notebook=0.2, desk_lamp_arm_01=0.3, rubber_boots=0.1, binoculars=0.3, sofa_03=0.5)

def geometry():
    import bpy
    L0 = rlib.scan_load
    def load(root, names, tris=None):
        S = L0(root, names)
        for n, k in DEC.items():
            if n not in S: continue
            out = []
            for (mi, P, N, UV, F, nd) in S[n]:
                me = bpy.data.meshes.new("d"); me.from_pydata(P.tolist(), [], F.tolist()); uv = me.uv_layers.new(name="u"); uv.data.foreach_set("uv", UV[F.ravel()].astype('f4').ravel()); ob = bpy.data.objects.new("d", me); bpy.context.scene.collection.objects.link(ob)
                import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bm.to_mesh(me); bm.free(); me.shade_smooth()
                md = ob.modifiers.new("d", 'DECIMATE'); md.ratio = k; e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); m.calc_loop_triangles(); nl = len(m.loops); lv = np.empty(nl, 'i4'); m.loops.foreach_get("vertex_index", lv); co = np.empty(len(m.vertices) * 3, 'f4'); m.vertices.foreach_get("co", co); no = np.empty(nl * 3, 'f4'); m.corner_normals.foreach_get("vector", no); u = np.empty(nl * 2, 'f4'); m.uv_layers[0].data.foreach_get("uv", u); tr = np.empty(len(m.loop_triangles) * 3, 'i4'); m.loop_triangles.foreach_get("loops", tr)
                co = co.reshape(-1, 3)[lv]; key = np.round(np.hstack([co * 1e5, no.reshape(-1, 3) * 100, u.reshape(-1, 2) * 1e4])).astype('i8'); _, ix, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); out.append((mi, co[ix].astype(float), no.reshape(-1, 3)[ix].astype(float), u.reshape(-1, 2)[ix].astype(float), inv[tr].reshape(-1, 3), nd)); e.to_mesh_clear(); bpy.data.objects.remove(ob)
            S[n] = out
        return S
    rlib.scan_load = C.scan_load = load; R, D, lamps = C.build(PH, {k: tuple(v) for k, v in json.load(open(SJ)).items()}); import rm_wire; rm_wire.wire(R, C); say("предметов", len(R.items), "граней", sum(len(c["F"]) for c in R.items)); return R, D, lamps

def cat(R):
    P, N, UV, F, M, I = [], [], [], [], [], []; n = 0
    for i, c in enumerate(R.items): P.append(c["P"]); N.append(c["N"]); UV.append(c["UV"]); F.append(c["F"] + n); M.append(c["M"].astype(int)); I.append(np.full(len(c["F"]), i)); n += len(c["P"])
    return [np.concatenate(q) for q in (P, N, UV, F, M, I)]

def split(R):
    """Крупные плоские островки → карта света; остальное → вершины. Невидимые грани (за пределами помещения, прижатые) убираются."""
    P, N, UV, F, M, I = cat(R); names = R.mats; fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); ar = np.linalg.norm(fn, axis=1) / 2; ok = ar > 1e-10; P0 = P; F, M, I, fn, ar = F[ok], M[ok], I[ok], fn[ok], ar[ok]; fn = fn / (2 * ar[:, None])
    nolm = np.array([(k.startswith(("scan_", "food_", "glass", "drink", "led", "water")) or rm_mats.MATS.get(k, {}).get("uv") == 1 and not k.startswith("sign")) for k in names]); cand = np.where((ar > 0.0003) & ~nolm[M])[0]
    d = np.einsum('ij,ij->i', P[F[cand, 0]], fn[cand]); key = np.round(np.hstack([fn[cand] * 200, d[:, None] * 2000, I[cand][:, None], M[cand][:, None]])).astype('i8'); _, g = np.unique(key, axis=0, return_inverse=True); g = g.ravel(); o = np.argsort(g, kind='stable'); isl = []
    for q in np.split(o, np.where(np.diff(g[o]))[0] + 1):
        f = cand[q]; lo = P[F[f]].min(1) - 1e-4; hi = P[F[f]].max(1) + 1e-4; k = len(f); par = np.arange(k)
        def find(a):
            while par[a] != a: par[a] = par[par[a]]; a = par[a]
            return a
        for a in range(k):
            t = np.where(np.all(lo <= hi[a], 1) & np.all(hi >= lo[a], 1))[0]
            for b in t:
                x, y = find(a), find(b)
                if x != y: par[y] = x
        r = np.array([find(a) for a in range(k)])
        for a in np.unique(r): isl.append(f[r == a])
    keep = np.ones(len(F), bool)
    # невидимые островки: точка чуть перед гранью закрыта чужой гранью ближе 4 мм или лежит вне помещений
    from mathutils.bvhtree import BVHTree; from mathutils import Vector
    bv = BVHTree.FromPolygons([tuple(p) for p in P], [tuple(int(a) for a in f) for f in F]); hid = 0; big = []; rs = np.random.RandomState(1); inside = getattr(C, "inside", None)
    for f in isl:
        if ar[f].sum() < getattr(C, "LM_MIN", 0.02): continue
        n = fn[f[0]]; vis = 0
        for _ in range(12):
            t = f[rs.choice(len(f), p=ar[f] / ar[f].sum())]; u, v = rs.rand(2); u, v = (1 - u, 1 - v) if u + v > 1 else (u, v); p = P[F[t, 0]] * (1 - u - v) + P[F[t, 1]] * u + P[F[t, 2]] * v
            if inside and not inside(p + n * 0.003): continue
            h = bv.ray_cast(Vector(p + n * 0.0002), Vector(n), 0.004)
            if h[0] is None: vis += 1
        if vis == 0: keep[f] = False; hid += 1; continue
        big.append(f)
    lm = np.zeros(len(F), bool); [lm.__setitem__(f, True) for f in big]; S = sum(ar[f].sum() for f in big); say("островков", len(big), "площадь %.0f м²" % S, "невидимых убрано", hid)
    # упаковка: полками по высоте, плотность подбирается
    ext = []
    for f in big:
        n = fn[f[0]]; a = np.argmax(np.abs(n)); Q = P[F[f]].reshape(-1, 3)
        if abs(n[a]) > 0.999: ux = np.eye(3)[(a + 1) % 3]; vx = np.eye(3)[(a + 2) % 3]
        else: e = P[F[f[0], 1]] - P[F[f[0], 0]]; ux = e / np.linalg.norm(e); vx = np.cross(n, ux)
        u = Q @ ux; v = Q @ vx
        if v.max() - v.min() > u.max() - u.min(): ux, vx, u, v = vx, ux, v, u
        ext.append((ux, vx, u.min(), v.min(), u.max() - u.min(), v.max() - v.min()))
    od = sorted(range(len(big)), key=lambda i: -ext[i][5]); PAD = 3
    def pack(k):
        x = y = row = 0; pos = {}
        for i in od:
            w = int(math.ceil(max(ext[i][4] * k, 1))) + 1 + 2 * PAD; h = int(math.ceil(max(ext[i][5] * k, 1))) + 1 + 2 * PAD
            if w > RES: return None
            if x + w > RES: x = 0; y += row; row = 0
            if y + h > RES: return None
            pos[i] = (x + PAD, y + PAD); x += w; row = max(row, h)
        return pos
    import rm_atlas; tris = []
    for i, f in enumerate(big): ux, vx, u0, v0, _, _ = ext[i]; Q = P[F[f]]; tris.append(np.stack([Q @ ux - u0, Q @ vx - v0], -1))
    lo, hi = 1.0, 400.0
    for _ in range(18): m = (lo + hi) / 2; lo, hi = (m, hi) if pack(m) else (lo, m)
    say("полками %.1f т/м" % lo); pos, lo = (pack(lo), lo) if "--fast" in A else rm_atlas.best(tris, RES, lo); say("плотность карты света %.1f т/м" % lo); U2 = np.zeros((len(F), 3, 2))
    for i, f in enumerate(big):
        ux, vx, u0, v0, _, _ = ext[i]; Q = P[F[f]]; U2[f, :, 0] = (pos[i][0] + 0.5 + (Q @ ux - u0) * lo) / RES; U2[f, :, 1] = (pos[i][1] + 0.5 + (Q @ vx - v0) * lo) / RES
    lamps = np.array([names[m].startswith("lamp") for m in M]); return P, N, UV, F, M, I, fn, lm & keep, keep & ~lm, U2, names, lo

def comp(P, N, UV, F, M, extra=None):
    """Сжать вершины набора граней."""
    f = F.ravel()
    if extra is None: ix, inv = np.unique(f, return_inverse=True); return P[ix], N[ix], UV[ix], inv.reshape(-1, 3), None, ix
    e = extra.reshape(-1, 2); key = np.hstack([f[:, None], np.round(e * RES * 16).astype('i8')]); _, a, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); return P[f[a]], N[f[a]], UV[f[a]], inv.ravel().reshape(-1, 3), e[a], f[a]

def bake(G, rest_m):
    import bpy; from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; cy = sc.cycles; cy.max_bounces = 7; cy.diffuse_bounces = 6; cy.glossy_bounces = 2; cy.transmission_bounces = 2; cy.sample_clamp_indirect = 6.0; cy.caustics_reflective = False; cy.caustics_refractive = False; cy.use_adaptive_sampling = False; sc.render.threads_mode = 'AUTO'
    names = G["names"]; mats = []; img = {}
    B = lambda P: np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1)
    im = bpy.data.images.new("lm", RES, RES, alpha=False, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
    for k in names:
        m = bpy.data.materials.new(k); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial"); em = rm_mats.MATS.get(k, {}).get("e", 0) if k.startswith("lamp") else 0
        if em: s = nt.nodes.new("ShaderNodeEmission"); s.inputs[0].default_value = (*lin(rm_mats.MATS[k]["c"]), 1); s.inputs[1].default_value = em; s.name = "E"
        else: s = nt.nodes.new("ShaderNodeBsdfDiffuse"); c = avg(k); s.inputs[0].default_value = (*c, 1)
        nt.links.new(s.outputs[0], out.inputs[0]); t = nt.nodes.new("ShaderNodeTexImage"); t.image = im; nt.nodes.active = t; mats.append(m)
    def mk(name, P, N, F, M, uv=None):
        me = bpy.data.meshes.new(name); me.vertices.add(len(P)); me.vertices.foreach_set("co", B(P).astype('f4').ravel()); me.loops.add(len(F) * 3); me.loops.foreach_set("vertex_index", F.astype('i4').ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, len(F) * 3, 3, dtype='i4')); me.polygons.foreach_set("material_index", M.astype('i4')); [me.materials.append(m) for m in mats]
        if uv is not None: l = me.uv_layers.new(name="LM"); l.data.foreach_set("uv", uv[F.ravel()].astype('f4').ravel())
        me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.normals_split_custom_set_from_vertices(B(N).astype('f4').tolist()); ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); return ob
    ob = mk("LM", *[G["lm"][k] for k in ("P", "N", "F", "M")], G["lm"]["U2"]); vt = G["vt"]; gl = np.array([k.startswith(("glass", "water")) for k in names])[vt["M"]]; ov = mk("VT", vt["P"], vt["N"], vt["F"][~gl], vt["M"][~gl]); ov.data.color_attributes.new("AO", 'FLOAT_COLOR', 'POINT'); ov.data.color_attributes.active_color = ov.data.color_attributes["AO"]
    bm_ = []
    if hasattr(C, "blockers"):          # преграды за окнами и закрытые двери: загораживают небо, в игру не выгружаются (там это модель здания)
        K = C.blockers(); kp, kn, _, kf, km, _ = cat(K)
        for k in K.mats:
            m = bpy.data.materials.new("bl_" + k); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o_ = nt.nodes.new("ShaderNodeOutputMaterial"); em = rm_mats.MATS.get(k, {}).get("e", 0) if k.startswith("lamp") else 0      # светильники соседних помещений светят через проёмы
            if em: d_ = nt.nodes.new("ShaderNodeEmission"); d_.inputs[0].default_value = (*lin(rm_mats.MATS[k]["c"]), 1); d_.inputs[1].default_value = em; d_.name = "E"
            else: d_ = nt.nodes.new("ShaderNodeBsdfDiffuse"); d_.inputs[0].default_value = (*avg(k), 1)
            nt.links.new(d_.outputs[0], o_.inputs[0]); bm_.append(m)
        me = bpy.data.meshes.new("BL"); me.from_pydata(B(kp).tolist(), [], kf.astype(int).tolist()); [me.materials.append(m) for m in bm_]; me.polygons.foreach_set("material_index", km.astype('i4')); me.update(); sc.collection.objects.link(bpy.data.objects.new("BL", me)); say("преград за окнами", len(kf))
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); wo = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground"); ge = nt.nodes.new("ShaderNodeNewGeometry"); sx = nt.nodes.new("ShaderNodeSeparateXYZ"); gt = nt.nodes.new("ShaderNodeMath"); gt.operation = 'LESS_THAN'; gt.inputs[1].default_value = 0.0; mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[3].default_value = 1.0; mr.inputs[4].default_value = 1.0      # земля: в солнечный день светит вверх в 1–2 раза ярче рассеянного неба, в пасмурный — 0.2; взято 1.0 (ОЦЕНКА)
    nt.links.new(ge.outputs["Incoming"], sx.inputs[0]); nt.links.new(sx.outputs[2], gt.inputs[0]); nt.links.new(gt.outputs[0], mr.inputs[0]); nt.links.new(mr.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], wo.inputs[0])
    for i, (c, n, sx_, sy_) in enumerate(C.PORTALS):          # порталы окон: небо считается без шума
        l = bpy.data.lights.new("p%d" % i, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx_; l.size_y = sy_; l.cycles.is_portal = True; o = bpy.data.objects.new("p%d" % i, l); sc.collection.objects.link(o); o.location = B(np.array([c], float))[0]; o.rotation_euler = Vector(B(np.array([n], float))[0]).to_track_quat('-Z', 'Y').to_euler()
    E = [m.node_tree.nodes["E"] for m in mats + bm_ if "E" in m.node_tree.nodes]; base = [e.inputs[1].default_value for e in E]; res = {}
    for kind in ("el", "sky"):
        bg.inputs[1].default_value = 1.0 if kind == "sky" else 0.0; [e.inputs[1].__setattr__("default_value", b if kind == "el" else 0.0) for e, b in zip(E, base)]
        for tgt, o, spp in (("VERTEX_COLORS", ov, SV), ("IMAGE_TEXTURES", ob, STEX)):
            fo = "%s/%s_%s.npy" % (OUT, kind, "v" if o is ov else "t")
            if (os.path.exists(fo) and "--again" not in A) or ("--only" in A and os.path.basename(fo)[:-4] not in A[A.index("--only") + 1].split(",")): continue
            cy.samples = spp; sc.render.bake.target = tgt; sc.render.bake.margin = 2; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; r = bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, target=tgt, use_clear=True)
            if o is ov: a = np.empty(len(o.data.vertices) * 4, 'f4'); o.data.color_attributes["AO"].data.foreach_get("color", a); a = a.reshape(-1, 4)[:, :3]
            else: a = np.empty(RES * RES * 4, 'f4'); im.pixels.foreach_get(a); a = a.reshape(RES, RES, 4)[..., :3]
            np.save(fo, a); say(kind, tgt, r, "среднее", a.reshape(-1, 3).mean(0).round(4), "макс", a.max().round(3))

if __name__ == "__main__":
    R, D, lamps = geometry(); P, N, UV, F, M, I, fn, lm, vt, U2, names, dens = split(R)
    a = comp(P, N, UV, F[lm], M[lm], U2[lm]); b = comp(P, N, UV, F[vt], M[vt]); G = dict(names=names, lm=dict(P=a[0], N=np.repeat(fn[lm], 3, 0)[:0] if False else a[1], UV=a[2], F=a[3], U2=a[4], M=M[lm]), vt=dict(P=b[0], N=b[1], UV=b[2], F=b[3], M=M[vt]))
    say("карта света: граней", lm.sum(), "вершин", len(a[0]), "| в вершинах: граней", vt.sum(), "вершин", len(b[0])); import pickle; pickle.dump(dict(G=G, items=[(c["name"], c["kind"], c["col"]) for c in R.items], ranges=[len(c["P"]) for c in R.items], R=R, D=D, lamps=lamps, dens=dens), open(OUT + "/geo.pkl", "wb"), 4)
    if STAGE != "geo": bake(G, None)
