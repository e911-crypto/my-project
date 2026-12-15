"""Нияра (character_01, сцена 67,6 кг в спецодежде) -> та же сцена со скелетом DEF (кости Female hunter, у тела b3 они те же
до 0,1 мм) и весами: тело — перенос весов hunter по ближайшей точке поверхности (сдвиг _shift из body_b3_bones.json),
стопы (у b3 свои, внутри ботинок) — стопа/голень по высоте; одежда — от тела по ближайшей точке; ботинки — жёстко к стопе;
глаза, уголки глаз, пучок, волосы, брови, ресницы — к кости головы. Каска убирается (в кабине без каски).
python rig.py -- out.blend"""
import bpy, sys, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = sys.argv[sys.argv.index('--') + 1]
W = '/home/user/medsim-3d/project/models/work/'
bpy.ops.wm.open_mainfile(filepath=W + 'character_01_67.6_workwear.blend', load_ui=False)
J = json.load(open(W + 'body_b3_bones.json')); SH = np.array(J['_shift']) / 1000.0
bpy.ops.import_scene.gltf(filepath='/home/user/medsim-3d/project/models/female_hunter.glb')
hr = bpy.data.objects['rig']; hb = bpy.data.objects['Body']
assert np.allclose(np.array(hr.matrix_world), np.eye(4), atol=1e-6), hr.matrix_world
DEFS = [b.name for b in hr.data.bones if b.name.startswith('DEF-')]
KEEP = [n for n in DEFS if n in J or any(n.startswith(p) for p in ('DEF-palm', 'DEF-f_', 'DEF-thumb'))]
print('кости', len(KEEP))
PAR = {'DEF-spine': None}
for i in range(1, 7): PAR['DEF-spine.%03d' % i] = 'DEF-spine' if i == 1 else 'DEF-spine.%03d' % (i - 1)
for s in ('L', 'R'):
    PAR.update({'DEF-pelvis.' + s: 'DEF-spine', 'DEF-thigh.' + s: 'DEF-spine', 'DEF-thigh.%s.001' % s: 'DEF-thigh.' + s, 'DEF-shin.' + s: 'DEF-thigh.%s.001' % s,
                'DEF-shin.%s.001' % s: 'DEF-shin.' + s, 'DEF-foot.' + s: 'DEF-shin.%s.001' % s, 'DEF-toe.' + s: 'DEF-foot.' + s,
                'DEF-shoulder.' + s: 'DEF-spine.003', 'DEF-upper_arm.' + s: 'DEF-shoulder.' + s, 'DEF-upper_arm.%s.001' % s: 'DEF-upper_arm.' + s,
                'DEF-forearm.' + s: 'DEF-upper_arm.%s.001' % s, 'DEF-forearm.%s.001' % s: 'DEF-forearm.' + s, 'DEF-hand.' + s: 'DEF-forearm.%s.001' % s,
                'DEF-breast.' + s: 'DEF-spine.002'})
for n in KEEP:                                  # кисть: ладонные кости и пальцы — по иерархии hunter, ближайший сохранённый предок
    if n in PAR: continue
    p = hr.data.bones[n].parent
    while p is not None and p.name not in KEEP and not p.name.startswith('DEF-hand'): p = p.parent
    PAR[n] = p.name if p is not None and p.name in KEEP else ('DEF-hand.L' if n.endswith('.L') else 'DEF-hand.R')
# ---- новый скелет: только DEF, без ограничений Rigify ----
bpy.context.view_layer.objects.active = hr; bpy.ops.object.mode_set(mode='EDIT')
EB = {n: (hr.data.edit_bones[n].head.copy(), hr.data.edit_bones[n].tail.copy(), hr.data.edit_bones[n].roll) for n in KEEP}
bpy.ops.object.mode_set(mode='OBJECT')
ad = bpy.data.armatures.new('ny'); ny = bpy.data.objects.new('ny', ad); bpy.context.scene.collection.objects.link(ny)
bpy.context.view_layer.objects.active = ny; bpy.ops.object.mode_set(mode='EDIT')
for n in KEEP:
    e = ad.edit_bones.new(n); e.head, e.tail, e.roll = EB[n]
for n in KEEP:
    if PAR.get(n): ad.edit_bones[n].parent = ad.edit_bones[PAR[n]]
bpy.ops.object.mode_set(mode='OBJECT')
# ---- веса hunter (лицевые и прочие DEF — к голове) ----
bi = {n: i for i, n in enumerate(KEEP)}
gmap = {}
for g in hb.vertex_groups:
    if not g.name.startswith('DEF-'): continue
    gmap[g.index] = bi.get(g.name, bi['DEF-spine.006'])
nH = len(hb.data.vertices); WH = np.zeros((nH, len(KEEP)))
for v in hb.data.vertices:
    for g in v.groups:
        if g.group in gmap: WH[v.index, gmap[g.group]] += g.weight
s = WH.sum(1); print('hunter: вершин без весов', int((s < 1e-6).sum())); WH /= np.maximum(s, 1e-9)[:, None]
HV = np.array([hb.matrix_world @ v.co for v in hb.data.vertices]) + SH; hb.data.calc_loop_triangles()
HT = np.array([t.vertices[:] for t in hb.data.loop_triangles]); hbvh = BVHTree.FromPolygons(HV.tolist(), HT.tolist())

def bary(P, A, B, C):
    v0, v1, v2 = B - A, C - A, P - A; d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
    den = d00 * d11 - d01 * d01; den = np.where(np.abs(den) < 1e-18, 1e-18, den); v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den
    L = np.clip(np.stack([1 - v - w, v, w], 1), 0, 1); return L / L.sum(1, keepdims=True)

def transfer(P, bvh, V, T, Wsrc):
    hits = [bvh.find_nearest(Vector(p)) for p in P]; loc = np.array([h[0] for h in hits]); fi = np.array([h[2] for h in hits])
    tri = T[fi]; L = bary(loc, V[tri[:, 0]], V[tri[:, 1]], V[tri[:, 2]])
    return (Wsrc[tri] * L[:, :, None]).sum(1)

body = bpy.data.objects['head']; assert np.allclose(np.array(body.matrix_world), np.eye(4))
BV = np.array([v.co[:] for v in body.data.vertices]); WB = transfer(BV, hbvh, HV, HT, WH)
# стопы b3 (свои, внутри ботинок): ниже 0,10 м — стопа, к 0,10 — переход в голень (веса hunter выше 0,10 сходятся с телом)
ft = BV[:, 2] < 0.10
for s in ('L', 'R'):
    m = ft & ((BV[:, 0] > 0) == (s == 'L'))
    t = np.clip((BV[m, 2] - 0.05) / 0.05, 0, 1); t = t * t * (3 - 2 * t)
    WB[m] = 0.0; WB[m, bi['DEF-foot.' + s]] = 1 - t; WB[m, bi['DEF-shin.%s.001' % s]] = t
BT = np.array([p.vertices[:] for p in body.data.polygons if len(p.vertices) == 3] or [[0, 0, 0]])
body.data.calc_loop_triangles(); BT = np.array([t.vertices[:] for t in body.data.loop_triangles]); bbvh = BVHTree.FromPolygons(BV.tolist(), BT.tolist())

def put_weights(o, Wm):
    for g in list(o.vertex_groups): o.vertex_groups.remove(g)
    gs = [o.vertex_groups.new(name=n) for n in KEEP]
    for j, g in enumerate(gs):
        idx = np.nonzero(Wm[:, j] > 1e-4)[0]
        for i in idx: g.add([int(i)], float(Wm[i, j]), 'REPLACE')
    md = o.modifiers.new('arm', 'ARMATURE'); md.object = ny; md.use_deform_preserve_volume = True
    # арматура — первым модификатором
    if o.modifiers.find('arm') > 0: o.modifiers.move(o.modifiers.find('arm'), 0)

put_weights(body, WB); print('тело: веса готовы')
for o in [o for o in bpy.data.objects if o.name.startswith('g_helmet')]: bpy.data.objects.remove(o)
for o in [o for o in bpy.data.objects if o.name.startswith('g_')]:
    P = np.array([v.co[:] for v in o.data.vertices]) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]
    if o.name.startswith('g_boot'):
        s = 'L' if P[:, 0].mean() > 0 else 'R'; Wg = np.zeros((len(P), len(KEEP))); Wg[:, bi['DEF-foot.' + s]] = 1.0
    else:
        Wg = transfer(P, bbvh, BV, BT, WB)
    put_weights(o, Wg); print('одежда', o.name, len(P))
for nm in ('eyeA', 'eyeB', 'canthA', 'canthB', 'bun', 'brow', 'lash_up', 'lash_lo', 'scalp', 'bunhair'):
    o = bpy.data.objects.get(nm)
    if o is None: continue
    mw = o.matrix_world.copy(); o.parent = ny; o.parent_type = 'BONE'; o.parent_bone = 'DEF-spine.006'; o.matrix_world = mw
for nm in [o.name for o in bpy.data.objects if o.name in ('rig', 'Body', 'Icosphere', 'Mouth', 'Scalp') or o.name.startswith(('Eyeball', 'Eyebrow', 'Eyelashes'))]:
    bpy.data.objects.remove(bpy.data.objects[nm])
for a in [a for a in bpy.data.armatures if a.name != 'ny' and a.users == 0]: bpy.data.armatures.remove(a)
bpy.ops.file.make_paths_absolute(); bpy.ops.wm.save_as_mainfile(filepath=OUT); print('СОХРАНЕНО', OUT)
