"""Нияра (character_01 из medsim-3d, сцена 67,6 кг в спецодежде) -> игровая модель GLB для Mining Industry Simulator.
В игру идёт только то, что видно: кожа головы, шеи и кистей (тело под одеждой удаляется), глаза и уголки глаз (цвет запекается),
волосы, брови и ресницы лентами, основа пучка, спецодежда и ботинки (тяжёлые детали упрощаются), каска — отдельными узлами
g_helmet_* (в помещении скрывается). Материалы — простые (цвет/текстура), имена сохраняются.
python export_game_workwear.py -- scene.blend out.glb   env: HAIR_CSTEP, HAIR_PSTEP, HAIR_W"""
import bpy, bmesh, sys, os, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]; SRC, OUT = a[0], os.path.abspath(a[1]); E = lambda k, d: float(os.environ.get(k, d))
PRJ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(SRC)))); TMP = os.path.join(os.path.dirname(OUT), "_tex"); os.makedirs(TMP, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=SRC, load_ui=False); OB = bpy.data.objects; sc = bpy.context.scene
GJ = json.load(open(os.path.join(PRJ, "models", "clothing", "workwear_set01", "full.json")))

def simple_mat(name, color=(1, 1, 1), image=None, rough=0.5, metal=0.0, alpha_image=False, vcol=None, double=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = tuple(color) + (1,); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if image is not None:
        ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = image; nt.links.new(ti.outputs["Color"], b.inputs["Base Color"])
        if alpha_image: nt.links.new(ti.outputs["Alpha"], b.inputs["Alpha"]); m.blend_method = "HASHED"
    if vcol:
        at = nt.nodes.new("ShaderNodeVertexColor"); at.layer_name = vcol
        if image is None: nt.links.new(at.outputs["Color"], b.inputs["Base Color"])
        else:
            mx = nt.nodes.new("ShaderNodeMixRGB"); mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0
            nt.links.new(ti.outputs["Color"], mx.inputs[1]); nt.links.new(at.outputs["Color"], mx.inputs[2]); nt.links.new(mx.outputs[0], b.inputs["Base Color"])
    m.use_backface_culling = not double; return m

def scaled_image(path, size, name):
    im = bpy.data.images.load(path); im.scale(*size); dst = os.path.join(TMP, name + ".jpg"); im.file_format = "JPEG"; im.save(filepath=dst, quality=92)
    out = bpy.data.images.load(dst); out.name = name; return out

def only(o):
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o

def bake_color(o, size):
    only(o); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02); bpy.ops.object.mode_set(mode="OBJECT")
    m = o.data.materials[0]; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); outn = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    em = nt.nodes.new("ShaderNodeEmission"); src = b.inputs["Base Color"].links[0].from_socket; nt.links.new(src, em.inputs["Color"]); nt.links.new(em.outputs["Emission"], outn.inputs["Surface"])
    img = bpy.data.images.new("bake_" + o.name, size, size, alpha=False); ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = img; nt.nodes.active = ti
    sc.render.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.device = "CPU"; sc.render.bake.margin = 8
    bpy.ops.object.bake(type="EMIT"); dst = os.path.join(TMP, "bake_%s.png" % o.name); img.filepath_raw = dst; img.file_format = "PNG"; img.save()
    out = bpy.data.images.load(dst); out.name = "tex_" + o.name; return out

def ribbons(o, cstep, pstep, width_mm, name, center):
    d = o.data; n = len(d.points); P = np.zeros(n * 3); d.attributes["position"].data.foreach_get("vector", P); P = P.reshape(-1, 3)
    R = np.zeros(n); d.attributes["radius"].data.foreach_get("value", R); nc = len(d.curves); first = np.zeros(nc, int); d.curves.foreach_get("first_point_index", first); cnt = np.zeros(nc, int); d.curves.foreach_get("points_length", cnt)
    hc = np.zeros(nc * 4); d.attributes["hcol"].data.foreach_get("color", hc); hc = hc.reshape(-1, 4); VV = []; CC = []; FF = []; base = 0
    for ci in range(0, nc, cstep):
        idx = np.arange(first[ci], first[ci] + cnt[ci]); keep = idx[::pstep]
        if keep[-1] != idx[-1]: keep = np.r_[keep, idx[-1]]
        if len(keep) < 2: continue
        p = P[keep]; t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12; rad = p - center; rad /= np.linalg.norm(rad, axis=1)[:, None] + 1e-12
        s = np.cross(t, rad); ln = np.linalg.norm(s, axis=1)[:, None]; s = np.where(ln > 1e-3, s / (ln + 1e-12), np.cross(t, [0, 0, 1.0]))
        w = (width_mm / 2000.0) * np.clip(R[keep] / (R[keep].max() + 1e-12), 0.25, 1.0)[:, None]; k = len(keep)
        VV.append(np.concatenate([p - s * w, p + s * w])); CC.append(np.tile(hc[ci], (2 * k, 1)))
        q = base + np.arange(k - 1); FF.append(np.concatenate([np.stack([q, q + k, q + k + 1], 1), np.stack([q, q + k + 1, q + 1], 1)])); base += 2 * k
    V = np.concatenate(VV); Cc = np.concatenate(CC); F = np.concatenate(FF)
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.reshape(-1)); me.loops.add(len(F) * 3); me.loops.foreach_set("vertex_index", F.reshape(-1))
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, len(F) * 3, 3)); me.polygons.foreach_set("loop_total", np.full(len(F), 3)); me.update()
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); ca = me.color_attributes.new("col", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", Cc.reshape(-1)); me.color_attributes.active_color = ca
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); print("ленты", name, "кривых", len(VV), "вершин", len(V)); return ob

objs = []
# ---------- 1. одежда и обувь: простые материалы, упрощение тяжёлых деталей
MATS = {}
for k, md in GJ["materials"].items():
    img = None
    if md.get("tex"):                                                                                    # надпись на спине: маска -> цвет + прозрачность
        src = bpy.data.images.load(os.path.join(PRJ, "models", "clothing", "workwear_set01", md["tex"])); w, h = src.size; al = np.array(src.pixels[:]).reshape(h, w, 4)[:, :, 0]
        px = np.zeros((h, w, 4), np.float32); px[:, :, :3] = np.array(md["color"]) ** (1 / 2.2); px[:, :, 3] = al
        img = bpy.data.images.new("print_rgba", w, h, alpha=True); img.pixels.foreach_set(px.reshape(-1)); dst = os.path.join(TMP, "back_print_rgba.png"); img.filepath_raw = dst; img.file_format = "PNG"; img.save(); img = bpy.data.images.load(dst)
    MATS["g_" + k] = simple_mat("g_" + k, color=md["color"], image=img, rough=md.get("rough", 0.6), metal=md.get("metal", 0.0), alpha_image=img is not None, double=True)
TARGET = {"g_boot_sole": 9000, "g_boot_welt": 5000, "g_boot_upper": 14000, "g_trouser_main": 22000, "g_jacket_navy": 16000, "g_jacket_lime": 11000, "g_helmet_shell": 9000,
          "g_stitch_jacket": 17000, "g_stitch_trouser": 12500, "g_seam_trouser": 15000, "g_boot_lace": 7500, "g_boot_counter": 5000, "g_boot_toecap": 5500, "g_boot_facing": 4500, "g_boot_tongue": 4000}
garm = [o for o in OB if o.type == "MESH" and o.name.startswith("g_")]; nv0 = sum(len(o.data.vertices) for o in garm)
occl_V = []; occl_F = []; base = 0
for o in garm:                                                                                           # заслон для проверки видимости кожи — одежда без каски (каска снимается)
    if o.name.startswith("g_helmet") or o.name.startswith(("g_stitch", "g_boot_lace", "g_boot_eyelet", "g_zip", "g_seam")): continue
    me = o.data; V = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3) + np.array(o.location); me.calc_loop_triangles()
    T = np.zeros(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", T); occl_V.append(V); occl_F.append(T.reshape(-1, 3) + base); base += len(V)
bvh = BVHTree.FromPolygons(np.concatenate(occl_V).tolist(), np.concatenate(occl_F).tolist()); print("заслон: треугольников", sum(len(f) for f in occl_F), flush=True)
for o in garm:
    old = o.data.materials[0].name.split(".")[0]; o.data.materials[0] = MATS[old]
    key = next((k for k in TARGET if o.name.startswith(k)), None)
    if key and len(o.data.vertices) > TARGET[key] * 1.15:
        only(o); md = o.modifiers.new("dec", "DECIMATE"); md.ratio = TARGET[key] / len(o.data.vertices); md.delimit = {"UV"} if o.data.uv_layers else set(); bpy.ops.object.modifier_apply(modifier="dec")
    for p in o.data.polygons: p.use_smooth = True
    objs.append(o)
print("одежда: вершин %d -> %d" % (nv0, sum(len(o.data.vertices) for o in garm)), flush=True)
# ---------- 2. кожа: только видимое (голова, шея, кисти)
head = OB["head"]; me = head.data; nV = len(me.vertices); C = np.zeros(nV * 3); me.vertices.foreach_get("co", C); C = C.reshape(-1, 3)
nF = len(me.polygons); cen = np.zeros(nF * 3); me.polygons.foreach_get("center", cen); cen = cen.reshape(-1, 3); nrm = np.zeros(nF * 3); me.polygons.foreach_get("normal", nrm); nrm = nrm.reshape(-1, 3)
DIRS = [np.array(d, float) / np.linalg.norm(d) for d in [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (1, 1, 0), (1, -1, 0), (-1, 1, 0), (-1, -1, 0), (1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1),
                                                         (1, 0, -1), (-1, 0, -1), (0, 1, -1), (0, -1, -1), (1, 1, 1), (1, -1, 1), (-1, 1, 1), (-1, -1, 1)]]
vis = cen[:, 2] > E("ZHEAD", 1.47)                                                                        # голова и верх шеи — целиком
for fi in np.where(~vis)[0]:
    o = Vector((cen[fi] + nrm[fi] * 0.0015).tolist())
    for d in DIRS:
        if d @ nrm[fi] < 0.05: continue
        if bvh.ray_cast(o, Vector(d.tolist()), 3.0)[0] is None: vis[fi] = True; break
fv = np.zeros(nF * 3, int)
tri3 = all(len(p.vertices) == 3 for p in me.polygons[:100])
vkeep = np.zeros(nV, bool)
for p in me.polygons:
    if vis[p.index]: vkeep[list(p.vertices)] = True
for _ in range(int(E("RINGS", 3))):                                                                       # запас под кромками одежды
    grow = vkeep.copy()
    for p in me.polygons:
        vs = list(p.vertices)
        if vkeep[vs].any(): grow[vs] = True
    vkeep = grow
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not vkeep[v.index]], context="VERTS"); bm.to_mesh(me); bm.free(); me.update()
print("кожа: вершин %d -> %d (видимых граней %d из %d)" % (nV, len(me.vertices), int(vis.sum()), nF), flush=True)
tex = os.path.join(PRJ, "textures", "character_01"); TS = 1.25
ca = me.color_attributes["tone"]; c = np.zeros(len(ca.data) * 4); ca.data.foreach_get("color", c); c = c.reshape(-1, 4); c[:, :3] /= TS; ca.data.foreach_set("color", c.reshape(-1)); me.color_attributes.active_color = ca
new = dict(skin=simple_mat("g_skin_head", image=scaled_image(os.path.join(tex, "head_tex114f_albedo.png"), (4096, 2048), "head_albedo"), rough=0.48, vcol="tone"),
           cap=simple_mat("g_cap", color=(0.3, 0.17, 0.13), rough=0.7), bodyskin=simple_mat("g_skin_body", image=scaled_image(os.path.join(tex, "skin_albedo_b3_v3.png"), (2048, 2048), "body_albedo"), rough=0.48, vcol="tone"))
for i, m in enumerate(list(me.materials)): me.materials[i] = new[m.name.split(".")[0]]
head.name = "Skin"; objs.append(head)
# ---------- 3. глаза, уголки, основа пучка
for nm in ("eyeA", "eyeB", "canthA", "canthB"):
    o = OB[nm]; img = bake_color(o, 1024 if nm.startswith("eye") else 512); o.data.materials[0] = simple_mat("g_" + nm, image=img, rough=0.12 if nm.startswith("eye") else 0.35); objs.append(o)
bun = OB["bun"]; bun.data.materials[0] = simple_mat("g_bun", color=(0.02, 0.014, 0.011), rough=0.6); objs.append(bun)
# ---------- 4. волосы, брови, ресницы — ленты
cenh = np.array([0.0, 0.0, 1.62]); hm = simple_mat("g_hair", rough=0.45, vcol="col", double=True); CS = int(E("HAIR_CSTEP", 2)); PS = int(E("HAIR_PSTEP", 4)); HW = E("HAIR_W", 1.1)
for nm, cs, ps, wmm in (("scalp", CS, PS, HW), ("bunhair", CS, PS, HW), ("brow", 1, 2, 0.16), ("lash_up", 1, 1, 0.14), ("lash_lo", 1, 1, 0.12)):
    ob = ribbons(OB[nm], cs, ps, wmm, "Hair_" + nm, cenh); ob.data.materials.append(hm); objs.append(ob)
# ---------- 5. выгрузка
zmin = min((o.matrix_world @ Vector(c_)).z for o in objs for c_ in o.bound_box); zmax = max((o.matrix_world @ Vector(c_)).z for o in objs for c_ in o.bound_box)
bpy.ops.object.select_all(action="DESELECT")
for o in objs: o.hide_set(False); o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True, export_apply=True, export_yup=True, export_morph=False, export_vertex_color="MATERIAL", export_tangents=False, export_materials="EXPORT",
                          export_image_format="AUTO", export_animations=False, export_skins=False, export_cameras=False, export_lights=False, export_extras=False)
tot = sum(len(o.data.vertices) for o in objs)
json.dump(dict(foot_z=zmin, top_z=zmax, verts=tot, helmet_prefix="g_helmet", source=os.path.basename(SRC)), open(OUT[:-4] + ".json", "w"), indent=1)
print("ГОТОВО %s: %.1f МБ, вершин %d, низ %.3f м, верх %.3f м" % (os.path.basename(OUT), os.path.getsize(OUT) / 1e6, tot, zmin, zmax))
