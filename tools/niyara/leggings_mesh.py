"""Лосины — отдельная ткань поверх кожи позы: зона от щиколоток до пояса (по координатам стоячей модели, атрибут ny_rest),
отступ от кожи, натяжение ткани (сглаживание) с упором в тело: в углубления сгибов ткань не заходит, промежность гладкая.
python leggings_mesh.py -- in.blend out.blend"""
import bpy, bmesh, sys, os, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.open_mainfile(filepath=a[0], load_ui=False); sc = bpy.context.scene
bo = bpy.data.objects["body_hunter"]; dg = bpy.context.evaluated_depsgraph_get()
# кожа с подразделением 1 (как в кадре) — основа ткани
sub = bo.modifiers["sub"]; lv = sub.levels; sub.levels = 1; dg.update()
me = bpy.data.meshes.new_from_object(bo.evaluated_get(dg)); sub.levels = lv
rc = np.zeros(len(me.vertices) * 3, np.float32); me.attributes["ny_rest"].data.foreach_get("vector", rc); rc = rc.reshape(-1, 3)
pa = np.zeros(len(me.vertices), np.int32); me.attributes["part"].data.foreach_get("value", pa)
WAIST, ANK = E("WAIST", 1.07), E("ANKLE", 0.17); NAME = os.environ.get("CLOTH", "leggings"); ARMX = E("ARMX", 0.2)
COL = tuple(float(x) for x in os.environ.get("COL", "0.30,0.55,0.80").split(","))
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
keep = []
for f in bm.faces:
    vs = [v.index for v in f.verts]; c = rc[vs].mean(0); p_ = np.bincount(pa[vs], minlength=5).argmax()
    arm = p_ in (1, 2) and abs(c[0]) > ARMX
    if ANK < c[2] < WAIST and not arm: keep.append(f)
kill = set(bm.faces) - set(keep); bmesh.ops.delete(bm, geom=list(kill), context='FACES')
# дыры исходной сетки в промежности — зашить (ткань сплошная); край пояса и щиколоток не трогаем
lay = bm.verts.layers.float_vector.get("ny_rest")
def rz(v): return v[lay] if lay is not None else v.co
hb = [e for e in bm.edges if e.is_boundary and all(abs(rz(v)[0]) < 0.09 and 0.72 < rz(v)[2] < WAIST - 0.03 for v in e.verts)]
nf0 = len(bm.faces)
print("краёв дыры", len(hb), "всего краёв", sum(1 for e in bm.edges if e.is_boundary))
if hb and E("PATCH", 1):                                                                      # заплатка веером от центра края
    vs_ = list({v for e in hb for v in e.verts}); cen = sum((v.co for v in vs_), Vector()) / len(vs_)
    vc = bm.verts.new(cen)
    if lay is not None: vc[lay] = sum((v[lay] for v in vs_), Vector()) / len(vs_)
    for e in hb:
        try: bm.faces.new((e.verts[0], e.verts[1], vc))
        except ValueError: pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
print("лосины: зашито дыр в промежности, новых граней %d" % (len(bm.faces) - nf0))
lm = bpy.data.meshes.new("leggings"); bm.to_mesh(lm); bm.free()
dg = bpy.context.evaluated_depsgraph_get(); sm = bpy.data.meshes.new_from_object(bo.evaluated_get(dg)); skin = BVHTree.FromPolygons([v.co.copy() for v in sm.vertices], [p.vertices[:] for p in sm.polygons])                                        # кожа в кадре (подразделение рендера)
P = np.array([v.co[:] for v in lm.vertices]); n = len(P)
rcl = np.zeros(n * 3, np.float32); lm.attributes["ny_rest"].data.foreach_get("vector", rcl); rcl = rcl.reshape(-1, 3)
adj = [[] for _ in range(n)]
for e in lm.edges: i, j = e.vertices; adj[i].append(j); adj[j].append(i)
bnd = np.zeros(n, bool)
bmx = bmesh.new(); bmx.from_mesh(lm)
for v in bmx.verts:
    if v.is_boundary: bnd[v.index] = True
bmx.free()
OFF = E("OFF", 0.0016)
# натяжение: сильнее в промежности и в паховых складках, слабее на бёдрах/голенях (ткань облегает)
crot = np.clip((0.07 - np.abs(rcl[:, 0])) / 0.03, 0, 1) * np.clip((rcl[:, 2] - 0.74) / 0.05, 0, 1) * np.clip((1.0 - rcl[:, 2]) / 0.05, 0, 1)
ten = np.clip(E("TEN0", 0.15) + 0.85 * crot, 0, 1)
def push_out(P):
    k = 0
    for i in range(n):
        loc, nrm, idx, d = skin.find_nearest(Vector(P[i]))
        if loc is None: continue
        dv = Vector(P[i]) - loc
        if dv.dot(nrm) < OFF: P[i] = np.array((loc + nrm * OFF)[:]); k += 1
    return k
push_out(P)
for it in range(int(E("TIT", 40))):
    L = np.array([P[adj[i]].mean(0) - P[i] if adj[i] else np.zeros(3) for i in range(n)])
    P += (0.5 * ten * ~bnd)[:, None] * L
    k = push_out(P)
cv = np.where((crot > 0.05) & ~bnd)[0]; nbc = [np.array(adj[i]) for i in cv]
def push_sel(P, sel):
    for i in sel:
        loc, nrm, idx, d = skin.find_nearest(Vector(P[i]))
        if loc is not None and (Vector(P[i]) - loc).dot(nrm) < OFF: P[i] = np.array((loc + nrm * OFF)[:])
for it in range(int(E("CIT", 400))):                                     # промежность: ткань натянута между бёдрами, гладкая
    L = np.array([P[nb].mean(0) - P[i] for i, nb in zip(cv, nbc)]); P[cv] += (0.6 * crot[cv])[:, None] * L
    if it % 10 == 9: push_sel(P, cv)
push_sel(P, cv)
print("лосины: вершин %d, в промежности натянуто %d, упор в кожу на последнем шаге %d" % (n, int((crot > 0.5).sum()), k))
lm.vertices.foreach_set("co", P.astype(np.float32).ravel()); lm.update()
lm.name = NAME; lo = bpy.data.objects.new(NAME, lm); sc.collection.objects.link(lo)
m = bpy.data.materials.new(NAME + "_fabric"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (*COL, 1); b.inputs["Roughness"].default_value = 0.6
if "Sheen Weight" in b.inputs: b.inputs["Sheen Weight"].default_value = 0.35
lm.materials.clear(); lm.materials.append(m)
for p in lm.polygons: p.use_smooth = True; p.material_index = 0
# кожа под тканью не рисуется (не проступает сквозь лосины): грани тела той же зоны — прозрачный материал
bme = bo.data; rcb = np.zeros(len(bme.vertices) * 3, np.float32); bme.attributes["ny_rest"].data.foreach_get("vector", rcb); rcb = rcb.reshape(-1, 3)
pab = np.zeros(len(bme.vertices), np.int32); bme.attributes["part"].data.foreach_get("value", pab)
mh = bpy.data.materials.get("under_fabric")
if mh is None:
    mh = bpy.data.materials.new("under_fabric"); mh.use_nodes = True; nt = mh.node_tree; nt.nodes.clear()
    o_ = nt.nodes.new("ShaderNodeOutputMaterial"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); nt.links.new(tr.outputs[0], o_.inputs[0])
if mh.name not in [m_.name for m_ in bme.materials if m_]: bme.materials.append(mh)
ih = [m_.name if m_ else "" for m_ in bme.materials].index(mh.name); nh = 0
for p in bme.polygons:
    vs = list(p.vertices); c = rcb[vs].mean(0); p_ = np.bincount(pab[vs], minlength=5).argmax()
    if ANK + E("UMARG", 0.02) < c[2] < WAIST - E("UMARG", 0.02) and not (p_ in (1, 2) and abs(c[0]) > ARMX): p.material_index = ih; nh += 1
print("кожа под тканью скрыта: граней %d" % nh)
bo.modifiers["sub"].render_levels = 1
bpy.ops.wm.save_as_mainfile(filepath=a[1])
