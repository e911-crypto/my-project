"""Видимость деталей снаружи — для эксплуатационной копии (оптимизация 3) и проверки правил oper_rules.py.
21.12.2026: правила по метке удаляли видимые снаружи детали — муфту ГТР 561-13-79862, фланец демпфера 561-01-71140, стаканы
ведущей шестерни моста 561-22-71312 / 71352; концы карданных валов и болты висели в воздухе (IMG_2630 / IMG_2631).

Способ: модель снимается ортогональной камерой с N сторон (точки Фибоначчи на сфере, снизу тоже). Cycles, 1 луч на пиксель,
без отражений; на все детали — один материал-излучатель с цветом объекта (Object Info → Color): R = номер детали / 65536,
G = 1 (метка детали; фон — 0). Кадр пишется в EXR float32 — номер читается без потерь. Деталь видна, если хотя бы в одном
виде у неё ≥ MINPX пикселей. Ограничение метода: деталь меньше пикселя (PX мм) не видна — поэтому удаляются только
невидимые детали, которые либо внутренние по правилам, либо крупнее MINSIZE (см. oper_hide.py).
Память: Workbench на полной модели не помещается (15 ГБ, процесс убит дважды); Cycles держит сцену в своём дереве.
Запуск: BLEND=show.blend [N=48] [RES=3000] [MINPX=2] OUT=папка python3 oper_visible.py → OUT/vis.json:
{имя детали: [наибольшее число пикселей в одном виде, число видов]}."""
import bpy, os, sys, math, time, json
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hd785_dev", "show"))
from oper_rules import is_internal  # noqa: E402

bpy.ops.wm.open_mainfile(filepath=os.environ["BLEND"])
N = int(os.environ.get("N", "48")); RES = int(os.environ.get("RES", "3000")); MINPX = int(os.environ.get("MINPX", "2"))
out = os.environ.get("OUT", "/tmp/oper_vis"); os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
bpy.context.view_layer.update()

meshes = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and o.visible_get()]
lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
for o in meshes:
    d = [o.matrix_world @ Vector(c) for c in o.bound_box]
    if max(p.x for p in d) - min(p.x for p in d) > 30 or max(p.y for p in d) - min(p.y for p in d) > 30:
        o.hide_render = True                         # грунт и плоскости больше машины
        continue
    for p in d:
        lo = Vector(map(min, lo, p)); hi = Vector(map(max, hi, p))
meshes = [o for o in meshes if not o.hide_render]
assert len(meshes) < 65535
for k, o in enumerate(meshes, 1):
    o.color = (k / 65536.0, 1.0, 0.0, 1.0)
print("деталей %d; габарит %s … %s" % (len(meshes), tuple(round(v, 2) for v in lo), tuple(round(v, 2) for v in hi)), flush=True)

mat = bpy.data.materials.new("vis_id"); mat.use_nodes = True
nt = mat.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
oi = nt.nodes.new("ShaderNodeObjectInfo"); em = nt.nodes.new("ShaderNodeEmission"); mo = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(oi.outputs["Color"], em.inputs["Color"]); em.inputs["Strength"].default_value = 1.0
nt.links.new(em.outputs[0], mo.inputs["Surface"])
mat.cycles.emission_sampling = "NONE"                 # иначе Cycles строит дерево света по всем светящимся треугольникам (16 млн) — 13 ГБ, OOM
# 21.12.2026: view_layer.material_override на полной модели — 13,3 ГБ и OOM (Cycles разворачивает общие сетки в копии), без неё
# 5,6 ГБ; поэтому материал ставится в слоты самих сеток (сессия временная, файл не сохраняется) — общие сетки остаются общими
_seen = set()
for o in meshes:
    me = o.data
    if me.name in _seen:
        continue
    _seen.add(me.name)
    if len(me.materials) == 0:
        me.materials.append(mat)
    for i in range(len(me.materials)):
        me.materials[i] = mat
w = bpy.data.worlds.new("w_vis"); w.color = (0, 0, 0); sc.world = w
w.use_nodes = True
for n in w.node_tree.nodes:
    if n.type == 'BACKGROUND':
        n.inputs["Strength"].default_value = 0.0

sc.render.engine = 'CYCLES'
cy = sc.cycles
cy.device = 'CPU'; cy.samples = 1; cy.use_adaptive_sampling = False; cy.use_denoising = False
cy.max_bounces = 0; cy.diffuse_bounces = 0; cy.glossy_bounces = 0; cy.transmission_bounces = 0; cy.transparent_max_bounces = 0
cy.film_exposure = 1.0
if not os.environ.get("NOFILT"):
    cy.filter_width = 0.01
sc.render.use_persistent_data = True
sc.render.resolution_x = sc.render.resolution_y = RES; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0.0
sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'; sc.render.image_settings.color_mode = 'RGB'
cam = bpy.data.objects.new("cam_vis", bpy.data.cameras.new("cam_vis")); sc.collection.objects.link(cam); sc.camera = cam
C = (lo + hi) / 2; R = (hi - lo).length / 2 + 0.05
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2 * R * 1.01; cam.data.clip_start = 0.05; cam.data.clip_end = 4 * R + 20
print("масштаб %.2f мм/пкс, видов %d" % (cam.data.ortho_scale / RES * 1000, N), flush=True)

best = np.zeros(len(meshes) + 1, np.int64); nview = np.zeros(len(meshes) + 1, np.int64)
g = math.pi * (3 - math.sqrt(5)); t0 = time.time()
fp = os.path.join(out, "v.exr")
for i in range(N):
    z = 1 - 2 * (i + 0.5) / N; r = math.sqrt(max(0.0, 1 - z * z)); a = g * i
    d = Vector((r * math.cos(a), r * math.sin(a), z))
    cam.location = C + d * (2 * R + 5)
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y' if abs(d.z) < 0.99 else 'X').to_euler()
    sc.render.filepath = fp
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(fp); px = np.empty(RES * RES * 4, np.float32); im.pixels.foreach_get(px); bpy.data.images.remove(im)
    px = px.reshape(-1, 4)
    m = px[:, 1] > 0.5
    v = px[m, 0] * 65536.0
    if i == 0:
        print("  проверка кодировки: нецелых номеров %d из %d пикселей деталей" % (int(np.sum(np.abs(v - np.rint(v)) > 1e-3)), len(v)), flush=True)
    ids = np.rint(v).astype(np.int64); ids = ids[(ids > 0) & (ids <= len(meshes))]
    cnt = np.bincount(ids, minlength=len(meshes) + 1)
    best = np.maximum(best, cnt); nview += cnt >= MINPX
    print("вид %2d/%d (%.2f %.2f %.2f): деталей в кадре %d (%.0f с)" % (i + 1, N, d.x, d.y, d.z, int((cnt >= MINPX).sum()), time.time() - t0), flush=True)

res = {o.name: [int(best[k]), int(nview[k])] for k, o in enumerate(meshes, 1)}
json.dump(res, open(os.path.join(out, "vis.json"), "w"), ensure_ascii=False)
cand = [o for o in meshes if is_internal(o)]
vis_c = [o for o in cand if res[o.name][1] > 0]
print("ВИДНЫ СНАРУЖИ: %d деталей из %d; внутренние по правилам: %d, из них видны снаружи %d" %
      (sum(1 for v in res.values() if v[1] > 0), len(meshes), len(cand), len(vis_c)), flush=True)
for o in sorted(vis_c, key=lambda o: -res[o.name][0]):
    print("VIS %-70s %-16s пикс %6d видов %2d" % (o.name[:70], o.users_collection[0].name[:16], res[o.name][0], res[o.name][1]))
