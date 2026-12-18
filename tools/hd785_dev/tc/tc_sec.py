"""Разрез ГТР по оси (половина w > 0 срезана): вид на плоскость разреза (орто) и 3/4 (перспектива), подписи по номерам мануала."""
import bpy, bmesh, sys, os, math, json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
src = sys.argv[-2]; out = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src)
B = lambda u, v, w: Vector((u, -w, v))
objs = [o for o in bpy.data.objects if o.type == 'MESH']
keep = []
for o in objs:
    xs = [(o.matrix_world @ Vector(c)).x for c in o.bound_box]
    if max(xs) < 0.035 and 'F3300-008026' not in o.name:
        keep.append(o)
    else:
        bpy.data.objects.remove(o, do_unlink=True)
# резак: половина y < 0 (w > 0)
MODE = os.environ.get("CUT", "half")
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
for v in bm.verts:
    if MODE == "half":
        v.co = Vector((v.co.x * 2.0, (v.co.y - 0.5) * 2.0, v.co.z * 2.0))
    else:                                    # четверть: w > 0 и v > 0 (Blender y < 0, z > 0)
        v.co = Vector((v.co.x * 2.0, (v.co.y - 0.5) * 2.0, (v.co.z + 0.5) * 2.0))
me = bpy.data.meshes.new("cut"); bm.to_mesh(me); bm.free()
cut = bpy.data.objects.new("cut", me); bpy.context.scene.collection.objects.link(cut)
n_cut = 0
for o in list(keep):
    ys = [(o.matrix_world @ Vector(c)).y for c in o.bound_box]
    zs = [(o.matrix_world @ Vector(c)).z for c in o.bound_box]
    inside = max(ys) <= 1e-5 and (MODE == "half" or min(zs) >= -1e-5)
    outside = min(ys) >= -1e-5 or (MODE != "half" and max(zs) <= 1e-5)
    if inside:
        bpy.data.objects.remove(o, do_unlink=True); keep.remove(o); continue
    if outside:
        continue
    m = o.modifiers.new("c", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.object = cut
    dg = bpy.context.evaluated_depsgraph_get()
    nm = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.remove(m); old = o.data; o.data = nm; bpy.data.meshes.remove(old); n_cut += 1
bpy.data.objects.remove(cut, do_unlink=True)
print("CUT", n_cut, "KEEP", len(keep), flush=True)
# цвета по деталям
def mat(name, rgb, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*rgb, 1)
    p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    return m
C = {
 'tc_pump': (0.93, 0.55, 0.42), 'tc_turbine': (0.45, 0.65, 0.92), 'tc_stator': (0.50, 0.82, 0.50),
 'drive_case': (0.86, 0.80, 0.66), 'lk_housing': (0.70, 0.70, 0.74), 'piston': (0.95, 0.85, 0.35),
 'lk_disc': (0.55, 0.38, 0.24), 'lk_plate': (0.80, 0.80, 0.82), 'boss': (0.72, 0.58, 0.88), 'tc_race': (0.35, 0.75, 0.75),
 'freewheel': (0.20, 0.55, 0.60), 'shaft': (0.55, 0.62, 0.75), 'turbine_shaft': (0.62, 0.62, 0.66), 'in_shaft': (0.66, 0.66, 0.70),
 'coupling': (0.60, 0.60, 0.64), 'retainer': (0.85, 0.65, 0.75), 'guide': (0.95, 0.70, 0.55), 'bearing': (0.82, 0.84, 0.88),
 'pto_case': (0.88, 0.88, 0.86), 'rear_housing': (0.80, 0.82, 0.80), 'seal': (0.18, 0.18, 0.19), 'oring': (0.18, 0.18, 0.19),
 'oilseal': (0.18, 0.18, 0.19), 'bushing': (0.80, 0.55, 0.25), 'nut': (0.50, 0.50, 0.54), 'bolt': (0.45, 0.45, 0.48),
 'washer': (0.65, 0.65, 0.68), 'snap': (0.35, 0.35, 0.38), 'eyebolt': (0.5, 0.5, 0.52),
}
MATS = {k: mat(k, c, 0.45) for k, c in C.items()}
dflt = mat('dflt', (0.7, 0.7, 0.72))
for o in keep:
    tag = o.name.split('@')[0]
    o.data.materials.clear(); o.data.materials.append(MATS.get(tag, dflt))
    for p in o.data.polygons: p.use_smooth = False
scn = bpy.context.scene
eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
scn.render.engine = os.environ.get('ENGINE') or ('BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else ('BLENDER_EEVEE' if 'BLENDER_EEVEE' in eng else 'CYCLES'))   # ENGINE=CYCLES — без GPU/EGL
if scn.render.engine == 'CYCLES': scn.cycles.samples = 24
w = bpy.data.worlds.new("w"); scn.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.30
scn.render.film_transparent = True
scn.view_settings.view_transform = 'Standard'
for rot, en in (((1.25, 0.0, -0.35), 1.1), ((0.5, 0.0, 0.9), 0.45)):     # свет со стороны разреза
    s = bpy.data.objects.new("sun", bpy.data.lights.new("sun", 'SUN')); s.data.energy = en; s.rotation_euler = rot
    scn.collection.objects.link(s)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); scn.collection.objects.link(cam); scn.camera = cam
# подписи: номер мануала, текст, точка (u, v) на плоскости разреза
LAB = [
 (1, "Муфта 561-13-79862", (-0.595, 0.105)), (2, "Входной вал 561-13-71351", (-0.55, 0.055)),
 (3, "Корпус 561-13-71010 / 561-13-83111", (-0.30, 0.30)), (4, "Корпус привода 561-13-71211", (-0.20, 0.249)),
 (5, "Бобышка 561-13-71531", (-0.27, 0.10)), (6, "Турбина 561-13-51520", (-0.205, 0.20)),
 (7, "Наружная обойма 561-13-72120", (-0.20, 0.0735)), (8, "Насос 561-13-71121", (-0.12, 0.19)),
 (9, "Держатель 561-13-71141", (-0.062, 0.135)), (10, "Вал статора (сб. 561-13-71020)", (-0.08, 0.053)),
 (11, "Втулка 561-13-72141", (-0.225, 0.062)), (12, "Муфта своб. хода 711-28-32160", (-0.19, 0.062)),
 (13, "Статор 561-13-52110", (-0.163, 0.108)), (14, "Диски 195-15-32710 ×3", (-0.2765, 0.175)),
 (15, "Поршень 561-13-77210", (-0.2935, 0.15)), (16, "Корпус блокировки 561-13-77110", (-0.318, 0.12)),
 (17, "Держатель 561-13-79372", (-0.398, 0.10)),
]
def render(name, W, H):
    scn.render.resolution_x, scn.render.resolution_y = W, H
    scn.render.filepath = os.path.join(out, name + '.png')
    bpy.ops.render.render(write_still=True)
    return [(n, t, world_to_camera_view(scn, cam, B(u, v, 0.0005))) for (n, t, (u, v)) in LAB]
res = {}
if os.environ.get("OVL"):
    # тот же масштаб и кадр, что вырез разреза smp/tc99_sec.png: x = 1397 + u·1974, y = 895 − v·1974, кадр 1798 × 1608
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1798 / 1974.0
    uc, vc = (899 - 1397) / 1974.0, (895 - 804) / 1974.0
    cam.location = B(uc, vc, 3.0); cam.rotation_euler = (B(0, 0, -1)).to_track_quat('-Z', 'Y').to_euler()
    render('tc_ovl_model', 1798, 1608)
elif MODE == "half":
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 0.78
    cam.location = B(-0.27, 0.0, 3.0); cam.rotation_euler = (B(0, 0, -1)).to_track_quat('-Z', 'Y').to_euler()
    res['tc_sec_ortho'] = [(n, t, (p.x, p.y)) for n, t, p in render('tc_sec_ortho', 1800, 1500)]
else:
    cam.data.type = 'PERSP'; cam.data.lens = 55
    tgt = B(-0.24, 0.02, 0.02); pos = B(-1.05, 0.62, 0.95)
    cam.location = pos; cam.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler()
    res['tc_sec_34'] = [(n, t, (p.x, p.y)) for n, t, p in render('tc_sec_34', 1800, 1300)]
json.dump(res, open(os.path.join(out, 'tc_sec_labels_%s.json' % MODE), 'w'), ensure_ascii=False)
print("DONE", flush=True)
