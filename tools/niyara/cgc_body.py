"""Тело — базовая сетка CG Cookie (CC-BY: указать «CG Cookie, Inc»): руки опущены вдоль тела (поворот только рук от плеча), её голова снята,
шея подогнана к нашей по высоте, ширине и глубине; голова и шея — наши. python cgc_body.py -- our.blend out.blend"""
import bpy, sys, os, numpy as np, math, bmesh
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d)); a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=S + a[0]); sc = bpy.context.scene; our = bpy.data.objects["cm_reom"]
our.modifiers["glute_ring"].show_viewport = False; our.modifiers["glute_ring"].show_render = False
oc = np.array([v.co[:] for v in our.data.vertices]); zfoot = oc[:, 2].min(); ZO = E("ZO", 1.545)
ring = lambda C, z0: C[np.abs(C[:, 2] - z0) < 0.006]
ro = ring(oc[oc[:, 1] < 0.2], ZO); ro = ro[np.abs(ro[:, 0]) < 0.09]
with bpy.data.libraries.load(S + "ext_body/cgc_character_female_basemesh.blend") as (src, dst): dst.objects = ["female_body_basemesh"]
b = dst.objects[0]; sc.collection.objects.link(b); bpy.context.view_layer.objects.active = b
for o in bpy.context.selected_objects: o.select_set(False)
b.select_set(True)
for m in list(b.modifiers):
    if m.type == 'MIRROR': bpy.ops.object.modifier_apply(modifier=m.name)
    elif m.type == 'SUBSURF': b.modifiers.remove(m)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
me = b.data; co = np.array([v.co[:] for v in me.vertices]); co[:, 0] -= 0.5 * (co[:, 0].max() + co[:, 0].min())
# масштаб: шея тела (на её высоте ~86 % роста) встаёт на высоту нашего среза шеи
zb0 = co[:, 2].min(); Hb = co[:, 2].max() - zb0; zneck_b = zb0 + E("NB", 0.862) * Hb
s = (ZO - zfoot) / (zneck_b - zb0); co = (co - [0, 0, zb0]) * s + [0, 0, zfoot]
rb = ring(co, ZO); rb = rb[np.abs(rb[:, 0]) < 0.09]
kx = (ro[:, 0].max() - ro[:, 0].min()) / max(rb[:, 0].max() - rb[:, 0].min(), 1e-4); ky = (ro[:, 1].max() - ro[:, 1].min()) / max(rb[:, 1].max() - rb[:, 1].min(), 1e-4)
cyo, cyb = 0.5 * (ro[:, 1].max() + ro[:, 1].min()), 0.5 * (rb[:, 1].max() + rb[:, 1].min())
t = np.clip((co[:, 2] - (ZO - E("NBL", 0.07))) / E("NBL", 0.07), 0, 1); t = t * t * (3 - 2 * t)
co[:, 0] *= 1 + t * (kx - 1); co[:, 1] = cyb + (co[:, 1] - cyb) * (1 + t * (ky - 1)) + (cyo - cyb)          # шея — по нашей; всё тело сдвинуто по глубине под нашу шею
print("масштаб тела %.4f; шея: ширина ×%.2f, глубина ×%.2f, сдвиг %.1f мм" % (s, kx, ky, (cyo - cyb) * 1e3))
# руки вниз: только рука (то, что дальше туловища по ширине), плавный переход у плеча
zs, xs = E("ZS", 1.415) * 0 + (zfoot + (E("ZS", 1.415) - 0.037) * 1.0), E("XS", 0.17); th = math.radians(E("TH", 40))
zz = np.array([0.95, 0.99, 1.07, 1.15, 1.23, 1.31, 1.39]); tw = np.array([0.171, 0.165, 0.149, 0.126, 0.113, 0.130, 0.138])
for sg in (1, -1):
    ax_ = sg * co[:, 0]; twz = np.interp(co[:, 2], zz, tw)
    arm = (ax_ > twz + 0.035) & (co[:, 2] > 0.80) & (co[:, 2] < 1.40)
    sh = np.clip((ax_ - 0.13) / 0.09, 0, 1) * ((co[:, 2] >= 1.40) & (co[:, 2] < 1.56)); sh = sh * sh * (3 - 2 * sh)
    w = np.where(arm, 1.0, sh); ang = -sg * th * w; dx = co[:, 0] - sg * xs; dz = co[:, 2] - zs
    nx = sg * xs + dx * np.cos(ang) - dz * np.sin(ang); nz = zs + dx * np.sin(ang) + dz * np.cos(ang); m_ = w > 0
    co[m_, 0], co[m_, 2] = nx[m_], nz[m_]
me.vertices.foreach_set("co", co.astype(np.float32).ravel()); me.update()
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > ZO + 0.012], context='VERTS'); bm.to_mesh(me); bm.free()
bm = bmesh.new(); bm.from_mesh(our.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < ZO - 0.012], context='VERTS'); bm.to_mesh(our.data); bm.free()
sub = b.modifiers.new("sub", 'SUBSURF'); sub.levels = 2; sub.render_levels = 2; b.name = "body_cgc"
print("тело CG Cookie: вершин %d; голова наша: вершин %d" % (len(me.vertices), len(our.data.vertices)))
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
