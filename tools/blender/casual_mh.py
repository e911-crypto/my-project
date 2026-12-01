"""Повседневная одежда вне смены (городок, общежитие, столовая): комплекты MakeHuman (CC0, системный пакет ассетов —
clothes/<имя>) на анатомических телах игры → game/assets/bodies/<пол>_<комплект>.glb (+ облегчённая копия _lod).
Посадка — по файлу .mhclo: каждая вершина вещи = Σ вес·опорная вершина базовой сетки + смещение (масштаб по опорным
расстояниям), поэтому вещь садится по фигуре с её морфами (стройнее/полнее), как в самом MakeHuman. Вершины тела под
вещью удаляются (delete_verts), голова тела убирается (голова персонажа — по фото), веса костей вещи — смесь весов
опорных вершин. Затем тело и вещи переводятся в позу покоя игры (руки вдоль тела) той же деформацией, что спецодежда.
Логотипы MakeHuman на футболках закрашиваются тканью. Цвет вершин — параметры ткани для шейдера (подол, низ брючин).
Запуск: PYTHONPATH=<bpy> python3 casual_mh.py <папка clothes/ из makehuman_system_assets_cc0.zip> [male|female] [--preview]"""
import sys, os, math, glob
import bpy, bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import body as B
import body_mh as BM

# комплекты: (имя, [вещи]); логотипов в итоговых текстурах нет
OUTFITS = {
    "male": [("casual1", ["male_casualsuit03", "shoes02"]),       # рубашка в полоску, джинсы, кроссовки
             ("casual2", ["male_casualsuit06", "shoes05"])],      # белая футболка, джинсы, белые кроссовки
    "female": [("casual1", ["female_casualsuit01", "shoes06"])],  # футболка, джинсы, кроссовки
}
# логотипы на развёртке (x0, y0, x1, y1 в пикселях 2048²) и сдвиг к чистой ткани (dx, dy)
LOGOS = {"female_casualsuit01": [((1455, 315, 1790, 640), (-360, 0))],
         "male_casualsuit06": [((905, 240, 1280, 415), (0, 175)), ((400, 235, 605, 340), (0, 120))]}
TMP = os.environ.get("CASUAL_TMP", "/tmp")
PLAIN_TOP = {"female_casualsuit01", "male_casualsuit06"}     # однотонный верх — в игре цвет по сотруднику (материал c_<вещь>_top)

def read_mhclo(path):
    sc = {}; refs = []; dtok = []; mode = None; obj = None
    for ln in open(path, encoding="utf-8", errors="ignore"):
        p = ln.split()
        if not p or p[0].startswith("#"): continue
        k = p[0]
        if k in ("x_scale", "y_scale", "z_scale"): sc["xyz".index(k[0])] = (int(p[1]), int(p[2]), float(p[3])); mode = None; continue
        if k == "obj_file": obj = p[1]; continue
        if k == "verts": mode = "v"; continue
        if k == "delete_verts": mode = "d"; continue
        if mode == "v":
            try: nums = [float(x) for x in p]
            except ValueError: continue                      # служебные строки между «verts» и ссылками (у обуви)
            if len(nums) == 9: refs.append(nums)
            elif len(nums) == 1: refs.append([nums[0]] * 3 + [1.0, 0.0, 0.0, 0.0, 0.0, 0.0])
            continue
        if mode == "d":
            if all(t == "-" or t.isdigit() for t in p): dtok += p
            else: mode = None
    dels = set(); i = 0
    while i < len(dtok):
        if i + 2 < len(dtok) and dtok[i + 1] == "-": dels.update(range(int(dtok[i]), int(dtok[i + 2]) + 1)); i += 3
        else: dels.add(int(dtok[i])); i += 1
    return obj, sc, refs, dels

def load_obj_faces(path):
    vts = []; faces = []; nv = 0
    for ln in open(path, encoding="utf-8", errors="ignore"):
        if ln.startswith("v "): nv += 1
        elif ln.startswith("vt "): vts.append([float(x) for x in ln.split()[1:3]])
        elif ln.startswith("f "):
            fc = []
            for t in ln.split()[1:]:
                q = t.split("/"); fc.append((int(q[0]) - 1, int(q[1]) - 1 if len(q) > 1 and q[1] else -1))
            faces.append(fc)
    return nv, vts, faces

def fit(refs, sc, P):
    """Положение вершин вещи в осях Blender (метры игры). Оси MakeHuman: x ↔ X, y ↔ Z, z ↔ −Y."""
    def s_(ax, pax):
        if ax not in sc: return 0.0
        a, b, d = sc[ax]; return abs(P[a][pax] - P[b][pax]) / d
    sx, sy, sz = s_(0, 0), s_(1, 2), s_(2, 1)
    out = []
    for r in refs:
        i1, i2, i3 = int(r[0]), int(r[1]), int(r[2])
        out.append(P[i1] * r[3] + P[i2] * r[4] + P[i3] * r[5] + Vector((r[6] * sx, -r[8] * sz, r[7] * sy)))
    return out

def clean_texture(name, folder):
    """Диффузная текстура с запечённым затенением (AO) и без логотипов → JPEG во временной папке."""
    from PIL import Image
    import numpy as np
    dif = glob.glob(os.path.join(folder, "*_diffuse.png"))[0]
    a = np.asarray(Image.open(dif).convert("RGBA")).astype(np.float32)
    rgb = a[..., :3]
    for (x0, y0, x1, y1), (dx, dy) in LOGOS.get(name, []):
        box = rgb[y0:y1, x0:x1]; src = rgb[y0 + dy:y1 + dy, x0 + dx:x1 + dx]
        border = np.concatenate([box[0], box[-1], box[:, 0], box[:, -1]])
        med = np.median(border, axis=0)
        diff = np.abs(box - med).sum(axis=2)
        m = (diff > 38).astype(np.float32)
        for _ in range(4):                                   # расширение маски на 4 пикселя (кромка надписи)
            m = np.maximum.reduce([m, np.roll(m, 1, 0), np.roll(m, -1, 0), np.roll(m, 1, 1), np.roll(m, -1, 1)])
        for _ in range(3):                                   # мягкий край
            m = (m + np.roll(m, 1, 0) + np.roll(m, -1, 0) + np.roll(m, 1, 1) + np.roll(m, -1, 1)) / 5.0
        rgb[y0:y1, x0:x1] = box * (1 - m[..., None]) + src * m[..., None]
    aos = glob.glob(os.path.join(folder, "*_ao.png"))
    if aos:
        ao = np.asarray(Image.open(aos[0]).convert("L").resize((rgb.shape[1], rgb.shape[0]))).astype(np.float32) / 255.0
        rgb *= (0.55 + 0.45 * ao)[..., None]
    out = os.path.join(TMP, "casual_%s_diffuse.jpg" % name)
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(out, quality=92)
    alpha = a[..., 3]
    return out, float(alpha.min()) < 250

def item_material(name, folder):
    mname = "c_" + name
    mt = bpy.data.materials.new(mname); mt.use_nodes = True; nt = mt.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    dif, _ = clean_texture(name, folder)
    im = bpy.data.images.load(dif); tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = im
    nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
    nrm = glob.glob(os.path.join(folder, "*_normal.png"))
    if nrm:
        im2 = bpy.data.images.load(nrm[0]); im2.colorspace_settings.name = "Non-Color"
        t2 = nt.nodes.new("ShaderNodeTexImage"); t2.image = im2; nm_ = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(t2.outputs["Color"], nm_.inputs["Color"]); nt.links.new(nm_.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.6 if name.startswith("shoes") else 0.85
    try:
        from PIL import Image
        import numpy as np
        c = np.asarray(Image.open(dif).convert("RGB").resize((64, 64))).reshape(-1, 3).mean(axis=0) / 255.0
        mt.diffuse_color = (*B.lin(tuple(c)), 1.0)
    except Exception: pass
    B.MATS.append(mname); B.MATERIALS[mname] = mt
    return mname

def _fit_fixes(M, J, fem, mats):
    """Обувь MakeHuman идёт вместе с носками — носки выше края обуви убираются (иначе проступали сквозь джинсы белыми
    пятнами), ткань брюк выталкивается поверх обуви. У женского комплекта — обычная прямая посадка (не облегающая):
    джинсы отстоят от тела на 7 мм больше, футболка — на 4 мм."""
    from mathutils.bvhtree import BVHTree
    shoe = {B.mi(m) for m in mats if m.startswith("c_shoes")}
    cloth = {B.mi(m) for m in mats if not m.startswith("c_shoes")}
    kill = [f for f in M.bm.faces if f.material_index in shoe and f.calc_center_median().z > 0.105]
    bmesh.ops.delete(M.bm, geom=kill, context="FACES")
    bmesh.ops.delete(M.bm, geom=[v for v in M.bm.verts if not v.link_faces], context="VERTS")
    M.bm.normal_update()
    if fem:
        hip = J["l-upper-leg"].z
        for v in M.bm.verts:
            ms = {f.material_index for f in v.link_faces}
            if not (ms & cloth) or (ms & shoe): continue
            e = 0.007 if v.co.z < hip + 0.03 else 0.004
            v.co += v.normal * e * B.sm(0.04, 0.10, v.co.z)            # у самой обуви — без раздува
        # прямой крой ниже колена: сечение брючины не уже окружности ≈36 см (обычные прямые джинсы, не «скинни»)
        for v in M.bm.verts:
            ms = {f.material_index for f in v.link_faces}
            if not (ms & cloth) or (ms & shoe): continue
            sd = "l" if v.co.x > 0 else "r"; Kn, An = J[sd + "-knee"], J[sd + "-ankle"]
            if not (0.05 < v.co.z < Kn.z + 0.04): continue
            t = max(0.0, min(1.0, (v.co.z - An.z) / max(0.01, Kn.z - An.z)))
            ax = An.lerp(Kn, t); r = Vector((v.co.x - ax.x, v.co.y - ax.y, 0.0)); rl = r.length
            rmin = 0.057 * (1.0 - B.sm(Kn.z - 0.02, Kn.z + 0.04, v.co.z)) + 0.0 * B.sm(Kn.z - 0.02, Kn.z + 0.04, v.co.z)
            if rl > 1e-4 and rl < rmin: v.co += r * ((rmin - rl) / rl) * B.sm(0.05, 0.09, v.co.z)
        M.bm.normal_update()
    M.bm.verts.index_update()
    sf = [f for f in M.bm.faces if f.material_index in shoe]
    if not sf: return
    bvh = BVHTree.FromPolygons([v.co.copy() for v in M.bm.verts], [[v.index for v in f.verts] for f in sf])
    moved = 0
    for v in M.bm.verts:
        if v.co.z > 0.2: continue
        ms = {f.material_index for f in v.link_faces}
        if not (ms & cloth) or (ms & shoe): continue
        hit = bvh.find_nearest(v.co, 0.03)
        if hit[0] is None: continue
        an = J["l-ankle"] if v.co.x > 0 else J["r-ankle"]
        out = Vector((hit[0].x - an.x, hit[0].y - an.y, 0.0))
        if out.length < 1e-6: continue
        out.normalize(); d = (v.co - hit[0]).dot(out)
        if d < 0.004: v.co += out * (0.004 - d); moved += 1
    print("носки обрезаны: граней", len(kill), "; брюки поверх обуви:", moved, "вершин")

def _crop_top(M, J, ti, ji, full):
    """Футболка короче (по просьбе заказчика — край на 5,3 см выше прежнего, ровно по горизонтали), пояс джинсов
    поднимается под новый край футболки с напуском 2 см и прижимается к талии по форме тела: кожа не открывается,
    слои не пересекаются."""
    from mathutils.bvhtree import BVHTree
    bm = M.bm
    tf = [f for f in bm.faces if f.material_index == ti and f.calc_center_median().z < 1.3]
    hem = min(min(v.co.z for v in f.verts) for f in tf)
    zc = hem + 0.053
    top_all = [f for f in bm.faces if f.material_index == ti]
    geom = list({v for f in top_all for v in f.verts}) + list({e for f in top_all for e in f.edges}) + top_all
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0.0, 0.0, zc), plane_no=(0.0, 0.0, 1.0))
    kill = [f for f in bm.faces if f.material_index == ti and f.calc_center_median().z < zc]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    # пояс джинсов: верхнее кольцо (граничные рёбра выше бедра) — по углу вокруг тела; подъём — плавно от бедра
    jf = [f for f in bm.faces if f.material_index == ji]
    jv = list({v for f in jf for v in f.verts})
    za = J["l-upper-leg"].z + 0.02
    ring = [v for v in jv if v.co.z > za + 0.05 and any(e.is_boundary for e in v.link_edges)]
    cx = sum(v.co.x for v in ring) / len(ring); cy = sum(v.co.y for v in ring) / len(ring)
    import math
    ang = lambda v: math.atan2(v.co.y - cy, v.co.x - cx)
    ra = sorted((ang(v), v.co.z) for v in ring)
    def top_at(a):
        best = min(ra, key=lambda q: abs((q[0] - a + math.pi) % (2 * math.pi) - math.pi))
        return best[1]
    target = zc + 0.02
    moved = []
    for v in jv:
        if v.co.z <= za: continue
        jt = top_at(ang(v))
        if jt <= za + 0.01: continue
        t = min(1.0, (v.co.z - za) / (jt - za))
        nz = za + (v.co.z - za) * (target - za) / (jt - za) if target > jt else v.co.z
        if nz != v.co.z: v.co.z = nz; moved.append((v, t))
    # прижатие к телу по форме талии (кожа целиком, включая скрытую под одеждой) с зазором 3 мм
    me = full.data                                    # уже в позе покоя игры, в тех же координатах, что и общая сетка
    bvh = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [list(p.vertices) for p in me.polygons])
    for v, t in moved:
        hit = bvh.find_nearest(v.co, 0.06)
        if hit[0] is None: continue
        p, n = hit[0], hit[1]
        d = (v.co - p).dot(n)
        if d > 0.003 or d < 0.0: v.co = v.co.lerp(p + n * 0.003, min(1.0, t * 1.2))
    bm.normal_update()
    print("футболка: край %.3f → %.3f м; пояс джинсов поднят до %.3f м, вершин %d" % (hem, zc, target, len(moved)))

def _sleeve_rigid(M, rig, J):
    """Рукав футболки ниже шва — жёстко к плечевой кости: вес плавно переходит на upperarm от 5 % до 25 % длины плеча
    (у самого шва веса художника MakeHuman сохраняются), дальше — только upperarm. Так рукав не раздувается шаром
    при подъёме руки: ткань едет вместе с рукой, а не растягивается между плечом и локтем."""
    gi = {b: i for i, b in enumerate(rig.order)}
    shirt = {B.mi(m) for m in ("c_female_casualsuit01", "c_female_casualsuit01_top")}
    M.bm.faces.ensure_lookup_table()
    n = 0
    for v in M.bm.verts:
        if not any(f.material_index in shirt for f in v.link_faces): continue
        c = v.co
        sd = "L" if c.x > 0.0 else "R"; s_ = "l" if sd == "L" else "r"
        sh = J[s_ + "-shoulder"]; el = J[s_ + "-elbow"]
        a = el - sh; d = c - sh
        t = d.dot(a) / a.length_squared
        if t < 0.0 or t > 0.9: continue
        if (d - a * t).length > 0.10: continue                     # только рукав у оси руки
        x = min(1.0, max(0.0, (t - 0.05) / 0.20)); w = x * x * (3.0 - 2.0 * x)
        if w < 0.01: continue
        dw = v[M.dl]
        for k in list(dw.keys()): dw[k] = dw[k] * (1.0 - w)
        dw[gi["upperarm." + sd]] = dw.get(gi["upperarm." + sd], 0.0) + w
        n += 1
    print("рукава: вершин привязано к плечу %d" % n)

def build(sex, outfit, items, src, preview=False):
    fem = sex == "female"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    B.MATS[:] = [m for m in B.MATS if not m.startswith("c_")]; B.make_materials()
    P, VT, F, groups, J0, k = BM.shaped(fem)
    rig = BM.build_rig(J0, fem); ao = BM.make_armature(rig); W = BM.game_weights()
    BM.rig_index_cache.clear(); BM.rig_index_cache.update({b: i for i, b in enumerate(rig.order)})
    data = []; dels = set()
    for nm in items:
        folder = os.path.join(src, nm)
        obj, sc, refs, dl_ = read_mhclo(os.path.join(folder, nm + ".mhclo"))
        nv, vts, faces = load_obj_faces(os.path.join(folder, obj or nm + ".obj"))
        if nv != len(refs): print("!", nm, "вершин", nv, "ссылок", len(refs)); continue
        dels |= dl_; data.append((nm, folder, fit(refs, sc, P), refs, vts, faces))
    # тело: без вершин под вещами и без головы (голова — по фото)
    head_v = {vi for vi, d in W.items() if d.get("head", 0.0) > 0.5}
    Fb = [(g, cs) for g, cs in F if g != "body" or not any(vi in dels or vi in head_v for vi, _ in cs)]
    body = BM.make_obj("mh_body", P, VT, Fb, {"body"}, W, rig, ao)
    tights = BM.make_obj("mh_tights", P, VT, F, {"helper-tights"}, W, rig, ao, uv=False)
    crop = fem and "female_casualsuit01" in items
    full = BM.make_obj("mh_full", P, VT, F, {"body"}, W, rig, ao, uv=False) if crop else None   # кожа целиком (и под одеждой)
    objs = []
    for nm, folder, pos, refs, vts, faces in data:
        mname = item_material(nm, folder)
        bm = bmesh.new(); dlay = bm.verts.layers.deform.verify(); uvl = bm.loops.layers.uv.verify()
        gi = {b: i for i, b in enumerate(rig.order)}
        bv = []
        for p, r in zip(pos, refs):
            v = bm.verts.new(p); acc = {}
            for vi, w in ((int(r[0]), r[3]), (int(r[1]), r[4]), (int(r[2]), r[5])):
                for b, ww in W.get(vi, {"pelvis": 1.0}).items(): acc[b] = acc.get(b, 0.0) + ww * w
            s = sum(acc.values()) or 1.0
            for b, ww in acc.items():
                if ww / s > 0.002: v[dlay][gi[b]] = ww / s
            bv.append(v)
        for fc in faces:
            try: f = bm.faces.new([bv[i] for i, _ in fc])
            except ValueError: continue
            f.smooth = True
            for lp, (_, ti) in zip(f.loops, fc):
                if ti >= 0: lp[uvl].uv = vts[ti]
        me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(o)
        for b in rig.order: o.vertex_groups.new(name=b)
        o.parent = ao; md = o.modifiers.new("Armature", "ARMATURE"); md.object = ao
        objs.append((o, mname))
    BM.to_game_rest(ao, [body, tights] + ([full] if full else []) + [o for o, _ in objs], fem)
    J = dict(J0)
    for sd, s_ in (("L", "l"), ("R", "r")):
        for bn, jn in (("upperarm", "shoulder"), ("forearm", "elbow"), ("hand", "hand"), ("thigh", "upper-leg"), ("shin", "knee"), ("foot", "ankle")):
            J[s_ + "-" + jn] = ao.data.bones[bn + "." + sd].head_local.copy()
    for nm in rig.order:
        h, t, par = rig.bones[nm]; bb = ao.data.bones[nm]; rig.bones[nm] = (bb.head_local.copy(), bb.tail_local.copy(), par)
    # сборка в одну сетку: кожа + вещи
    M = B.Mesh("body", rig)
    gi_ = {b: i for i, b in enumerate(rig.order)}
    LEGB = [gi_[b] for b in ("thigh.L", "thigh.R", "shin.L", "shin.R", "foot.L", "foot.R")]
    for o, mname in [(body, "m_skin")] + objs:
        n0 = len(M.bm.faces); M.bm.from_mesh(o.data); M.bm.faces.ensure_lookup_table()
        top = None
        if mname.startswith("c_") and not mname.startswith("c_shoes") and mname[2:] in PLAIN_TOP:
            top = mname + "_top"
            if top not in B.MATS:
                mt2 = B.MATERIALS[mname].copy(); mt2.name = top                # та же текстура, своё имя — игра узнаёт верх
                B.MATS.append(top); B.MATERIALS[top] = mt2
        dl_ = M.bm.verts.layers.deform.verify(); uv_ = M.bm.loops.layers.uv.verify()
        for i in range(n0, len(M.bm.faces)):
            f = M.bm.faces[i]; f.material_index = B.mi(mname)
            if top is not None and mname == "c_female_casualsuit01":
                # футболка и джинсы — одна сетка: верх — по развёртке атласа (верхняя половина — перед и спинка футболки,
                # справа внизу — рукава); по высоте и весам ног часть пояса джинсов попадала в «футболку» и красилась
                # в её цвет (ступенчатые пятна на поясе)
                uc = sum((lp[uv_].uv for lp in f.loops), Vector((0.0, 0.0))) / len(f.loops)
                if uc.y > 0.575 or (uc.x > 0.725 and f.calc_center_median().z > 1.2): f.material_index = B.mi(top)
            elif top is not None:                     # верх (футболка): выше пояса и не на ногах
                lw_ = sum(sum(v[dl_].get(k, 0.0) for k in LEGB) for v in f.verts) / len(f.verts)
                if lw_ < 0.3 and f.calc_center_median().z > J["l-upper-leg"].z + 0.02: f.material_index = B.mi(top)
    M.dl = M.bm.verts.layers.deform.verify(); M.uvl = M.bm.loops.layers.uv.verify()
    if crop: _crop_top(M, J, B.mi("c_female_casualsuit01_top"), B.mi("c_female_casualsuit01"), full)
    for o in [body, tights] + ([full] if full else []) + [o for o, _ in objs]: bpy.data.objects.remove(o)
    _fit_fixes(M, J, fem, [m for _, m in objs] + [m + "_top" for _, m in objs if m + "_top" in B.MATS])
    BM.nails(M, rig, J, fem)
    BM.mh_cloth_weights(M, rig, J, fem)
    if fem and "female_casualsuit01" in items: _sleeve_rigid(M, rig, J)
    cl = M.bm.loops.layers.color.get("Col")
    shoes_i = {B.mi(m) for _, m in objs if m.startswith("c_shoes")}
    for f in M.bm.faces:                                         # обувь — жёсткая (без колыхания)
        if f.material_index in shoes_i and cl is not None:
            for lp in f.loops: lp[cl] = (0.0, 0.0, 0.0, 0.0)
    # подошвы обуви — на уровне земли (тело и скелет поднимаются на толщину подошвы)
    zmin = min(v.co.z for v in M.bm.verts)
    if zmin < -0.001:
        dz = -zmin
        for v in M.bm.verts: v.co.z += dz
        bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode="EDIT")
        for eb in ao.data.edit_bones: eb.head.z += dz; eb.tail.z += dz
        bpy.ops.object.mode_set(mode="OBJECT")
        print("подошва: тело поднято на %.1f мм" % (dz * 1000))
    print("ГОТОВО", sex, outfit, "вершин", len(M.bm.verts), "граней", len(M.bm.faces))
    o = M.finish(ao, subsurf=2 if sex == "female" else 1)        # женская фигура — плотнее (×16 к исходной сетке): гладкие плечи, бёдра, складки
    if preview:
        sc_ = bpy.context.scene; sc_.render.engine = "BLENDER_WORKBENCH"; sc_.display.shading.light = "STUDIO"
        sc_.display.shading.color_type = "TEXTURE"; sc_.render.resolution_x = 900; sc_.render.resolution_y = 1100
        sc_.display.shading.show_backface_culling = True; sc_.display.shading.show_specular_highlight = False
        w = bpy.data.worlds.new("w"); w.color = (0.42, 0.45, 0.5); sc_.world = w
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc_.collection.objects.link(cam); sc_.camera = cam; cam.data.lens = 55
        for nm, pos, tg in (("front", (0.0, -4.4, 1.0), (0, 0, 0.92)), ("back", (0.0, 4.4, 1.0), (0, 0, 0.92)), ("side", (4.4, 0.0, 1.0), (0, 0, 0.92)),
                            ("upper", (0.6, -1.5, 1.35), (0.0, 0, 1.25)), ("feet", (0.35, -0.9, 0.25), (0.0, 0, 0.1))):
            cam.location = pos; cam.rotation_euler = (Vector(tg) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
            sc_.render.filepath = os.path.join(HERE, "../../shots/faces/casual_%s_%s_%s.png" % (sex, outfit, nm)); bpy.ops.render.render(write_still=True)
        return
    os.makedirs(B.OUT, exist_ok=True)
    path = os.path.join(B.OUT, "%s_%s.glb" % (sex, outfit))
    kw = dict(export_format="GLB", export_apply=True, export_yup=True, export_skins=True, export_image_format="JPEG",
              export_vertex_color="ACTIVE", export_all_vertex_colors=True, export_active_vertex_color_when_no_material=True)
    bpy.ops.export_scene.gltf(filepath=path, **kw)
    print("ЭКСПОРТ", path, os.path.getsize(path) // 1024, "КБ")
    for md in o.modifiers:
        if md.type == "SUBSURF": md.levels = 0; md.render_levels = 0
    lp = os.path.join(B.OUT, "%s_%s_lod.glb" % (sex, outfit))
    bpy.ops.export_scene.gltf(filepath=lp, **kw)
    print("ЭКСПОРТ", lp, os.path.getsize(lp) // 1024, "КБ")

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    src = args[0]; sexes = [a for a in args[1:] if a in ("male", "female")] or ["male", "female"]
    only = [a for a in args[1:] if a.startswith("casual")]
    for sex in sexes:
        for outfit, items in OUTFITS[sex]:
            if only and outfit not in only: continue
            build(sex, outfit, items, src, preview="--preview" in sys.argv)
