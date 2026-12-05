"""Выгрузка сидящей фигуры (figure_sit.blend) в игру: game/assets/heads/figure_sit.glb (папка не выкладывается в репозиторий — в модели лицо по фото).
Что делается: рисунок спецодежды и кожа запекаются в текстуру тела; лицо (фото + чистая кожа по краю + плавный край) — в текстуру с прозрачностью;
волосы-кривые превращаются в полоски-пряди с цветом по вершинам; материалы упрощаются до стандартных (их донастраивает игра).
python export_game.py -- [src.blend] [out.glb]"""
import bpy, bmesh, math, os, sys, json, numpy as np
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC = a[0] if len(a) > 0 else "nw/figure_sit.blend"; OUT = a[1] if len(a) > 1 else "/home/user/my-project/game/assets/heads/figure_sit.glb"
TX = S + os.environ.get("EXP_TX", "nw/game_tex/"); RIGPREP = os.environ.get("EXP_RIGPREP", "")      # RIGPREP: заготовка для скелетной модели (моргание сохраняется, выгрузки нет); os.makedirs(TX, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=S + SRC)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 2; sc.cycles.use_denoising = False
O = bpy.data.objects
def lin(c): c = np.asarray(c, float) / 255; return np.where(c < 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def only(o):
    bpy.ops.object.select_all(action='DESELECT'); o.hide_render = False; o.hide_set(False); o.select_set(True); bpy.context.view_layer.objects.active = o
def new_img(name, w, h, alpha=False, data=False):
    im = bpy.data.images.new(name, w, h, alpha=alpha); im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return im
def bake(o, imgs, btype, margin=24):
    """imgs: {имя материала: изображение}; материалы без записи получают заглушку"""
    dummy = new_img("_dummy", 8, 8); made = []
    for m in o.data.materials:
        if m is None: continue
        nt = m.node_tree; n = nt.nodes.new("ShaderNodeTexImage"); n.image = imgs.get(m.name, dummy); nt.nodes.active = n; made.append((nt, n))
    only(o)
    if btype == 'DIFFUSE': bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, margin=margin, use_clear=True)
    else: bpy.ops.object.bake(type=btype, margin=margin, use_clear=True)
    for nt, n in made: nt.nodes.remove(n)
def px(im): w, h = im.size; return np.array(im.pixels[:], np.float32).reshape(h, w, -1)
def save(arr, path, alpha=False):
    import cv2
    a8 = np.clip(arr[::-1] * 255 + 0.5, 0, 255).astype(np.uint8)
    cv2.imwrite(path, a8[..., [2, 1, 0, 3]] if alpha else a8[..., [2, 1, 0]], [cv2.IMWRITE_JPEG_QUALITY, 93] if path.endswith(".jpg") else [])
def pmat(name, rgb=None, img=None, rough=0.6, metal=0.0, alpha=False, vcol=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if rgb is not None: b.inputs["Base Color"].default_value = (*rgb, 1)
    if img is not None:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        if alpha: nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"]); m.blend_method = 'BLEND'
    if vcol:
        v = nt.nodes.new("ShaderNodeVertexColor"); v.layer_name = vcol; nt.links.new(v.outputs["Color"], b.inputs["Base Color"])
    return m
def freeze_keys(o, keep=()):
    if not o.data.shape_keys: return
    kb = o.data.shape_keys.key_blocks
    if RIGPREP and any(k_ in kb for k_ in keep):                       # оставить только «моргание»
        only(o)
        for k_ in [k_.name for k_ in kb if k_.name != "Basis" and k_.name not in keep]: o.shape_key_remove(kb[k_])
        for k_ in kb: k_.value = 0.0
        return
    only(o); bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
def load(path): im = bpy.data.images.load(path); im.pack(); return im
skinE = lin(json.load(open(S + "nw/head2.json"))["skinE"])
# ---------------- тело: рисунок куртки/брюк и кожа -> одна текстура
body = O["mh_body"]; freeze_keys(body)
ms = bpy.data.materials["skin"]; nt = ms.node_tree; pb = nt.nodes["Principled BSDF"]; pb.inputs["Base Color"].default_value = (*skinE, 1)
nt.links.new(pb.outputs[0], nt.nodes["Material Output"].inputs[0])                       # без подмешивания свечения: игра освещает кожу сама
BW = int(os.environ.get("EXP_BODY", 4096)); bi = new_img("figure_body", BW, BW)
bake(body, {m.name: bi for m in body.data.materials if m}, 'DIFFUSE'); save(px(bi), TX + "figure_body.jpg"); bimg = load(TX + "figure_body.jpg")
rough = {"skin": 0.55, "jacket": 0.85, "pants": 0.85, "scalp": 0.7}; newm = {}
for i, m in enumerate(list(body.data.materials)):
    key = "skin" if m.name == "skin" else ("scalp" if m.name == "scalp" else "cloth")
    if key not in newm: newm[key] = pmat("figure_" + key, img=bimg, rough=rough.get(m.name, 0.85))
    body.data.materials[i] = newm[key]
print("body baked", BW)
# ---------------- лицо: цвет (фото + чистая кожа по краю) и прозрачность края
face = O["face"]; freeze_keys(face, ("blink",))
mf = bpy.data.materials["face_photo"]; nt = mf.node_tree; ph = bpy.data.images["photo_fix.jpg"]; FW, FH = ph.size[0] * 2, ph.size[1] * 2
fc = new_img("figure_face_c", FW, FH); bake(face, {"face_photo": fc}, 'EMIT', margin=32); C = px(fc)[..., :3]
em = nt.nodes["Emission"]; at = [n for n in nt.nodes if n.bl_idname == "ShaderNodeAttribute" and n.attribute_name == "fade"][0]
for l in list(em.inputs[0].links): nt.links.remove(l)
nt.links.new(at.outputs["Fac"], em.inputs[0])
fa = new_img("figure_face_a", FW, FH, data=True); bake(face, {"face_photo": fa}, 'EMIT', margin=0); A = px(fa)[..., :1]
save(np.dstack([C, A]), TX + "figure_face.png", alpha=True); fimg = load(TX + "figure_face.png")
mface = pmat("figure_face", img=fimg, rough=0.55, alpha=True); mmouth = pmat("figure_mouth", rgb=(0.034, 0.005, 0.006), rough=0.9)
for i, m in enumerate(list(face.data.materials)): face.data.materials[i] = mmouth if m.name == "mouth_bg" else mface
print("face baked", FW, FH, "alpha range", float(A.min()), float(A.max()))
# ---------------- глаза, накладки век, ресницы, брови, зубы
for nm in ("eye_L", "eye_R"):
    o = O[nm]; im = [n.image for n in o.data.materials[0].node_tree.nodes if n.bl_idname == "ShaderNodeTexImage"][0]
    o.data.materials[0] = pmat("figure_" + nm.lower(), img=im, rough=0.08)
dimg = bpy.data.images["eye_decal.png"]; mdec = pmat("figure_decal", img=dimg, rough=0.6, alpha=True)
for nm in ("decal_L", "decal_R"): freeze_keys(O[nm], ("blink",)); O[nm].data.materials[0] = mdec
freeze_keys(O["lashes"], ("blink",)); O["lashes"].data.materials[0] = pmat("figure_lash", rgb=(0.22, 0.15, 0.136), rough=0.7)
freeze_keys(O["teeth"]); O["teeth"].data.materials[0] = pmat("figure_tooth", rgb=(0.597, 0.563, 0.51), rough=0.3)
O["brows"].data.materials[0].name = "figure_brow"
bpy.data.objects.remove(O["nose_base"])                                                   # накладка низа носа видна только снизу — в игре не нужна
# ---------------- ногти: рисунок «френч» -> текстура
nl = O["nails"]; ni = new_img("figure_nails", 512, 512); bake(nl, {m.name: ni for m in nl.data.materials if m}, 'DIFFUSE', margin=8); save(px(ni), TX + "figure_nails.jpg")
nl.data.materials[0] = pmat("figure_nail", img=load(TX + "figure_nails.jpg"), rough=0.16)
# ---------------- волосы: кривые -> полоски-пряди
h = O["hair"]; hd = h.data; NP = len(hd.points); NC = len(hd.curves); PPC = NP // NC
P = np.zeros(NP * 3, np.float32); hd.attributes["position"].data.foreach_get("vector", P); P = P.reshape(NC, PPC, 3)
R = np.zeros(NP, np.float32); hd.attributes["radius"].data.foreach_get("value", R); R = R.reshape(NC, PPC)
STEP = float(os.environ.get("EXP_HSTEP", 2.5)); NPT = int(os.environ.get("EXP_HPTS", 16)); WID = float(os.environ.get("EXP_HWID", 3.4))
sel = np.unique(np.round(np.arange(0, NC, STEP)).astype(int)); sel = sel[sel < NC]; ti = np.linspace(0, PPC - 1, NPT)
i0 = np.floor(ti).astype(int); i1 = np.minimum(i0 + 1, PPC - 1); fr = (ti - i0)[None, :, None]
Q = P[sel][:, i0] * (1 - fr) + P[sel][:, i1] * fr; RR = R[sel][:, i0] * (1 - fr[..., 0]) + R[sel][:, i1] * fr[..., 0]; NSd = len(sel)
Cc = P[:, 0].mean(0) + np.array([0, 0, -0.05])                                            # центр головы (корни прядей)
tg = np.gradient(Q, axis=1); tg /= np.maximum(np.linalg.norm(tg, axis=2, keepdims=True), 1e-9)
out = Q - Cc[None, None, :]; out /= np.maximum(np.linalg.norm(out, axis=2, keepdims=True), 1e-9)
side = np.cross(tg, out); side /= np.maximum(np.linalg.norm(side, axis=2, keepdims=True), 1e-9)
u = np.linspace(0, 1, NPT)[None, :]; taper = np.clip((1 - u) / 0.12, 0.25, 1.0)
half = (RR * WID * taper)[..., None] * side
VA = Q - half; VB = Q + half; V = np.stack([VA, VB], axis=2).reshape(-1, 3)                 # (прядь, точка, сторона)
idx = np.arange(NSd * NPT * 2).reshape(NSd, NPT, 2)
F = np.stack([idx[:, :-1, 0], idx[:, :-1, 1], idx[:, 1:, 1], idx[:, 1:, 0]], axis=-1).reshape(-1, 4)
rng = np.random.default_rng(7); rnd = rng.random(NSd)[:, None]
root = lin((132, 106, 74)); mid = lin((196, 170, 124)); tip = lin((214, 190, 146))
t1 = np.clip(u / 0.30, 0, 1)[..., None]; t2 = np.clip((u - 0.30) / 0.70, 0, 1)[..., None]
col = (root[None, None, :] * (1 - t1) + mid[None, None, :] * t1) * (1 - t2) + tip[None, None, :] * t2
col = col * (0.80 + 0.40 * rnd)[..., None]                                                 # пряди светлее и темнее
# глубина в причёске: пряди ближе к голове темнее (взаимное затенение, которого нет у простого освещения)
dist = np.linalg.norm(Q - Cc[None, None, :], axis=2); dirq = np.round(out * 9).astype(int); keyq = dirq[..., 0] * 10000 + dirq[..., 1] * 100 + dirq[..., 2]
ku, inv = np.unique(keyq, return_inverse=True); inv = inv.reshape(keyq.shape); dmax = np.zeros(len(ku)); np.maximum.at(dmax, inv, dist); dmin = np.full(len(ku), 9.0); np.minimum.at(dmin, inv, dist)
dep = (dist - dmin[inv]) / np.maximum(dmax[inv] - dmin[inv], 0.004); col = col * (0.62 + 0.38 * np.clip(dep, 0, 1))[..., None]
colv = np.repeat(col[:, :, None, :], 2, axis=2).reshape(-1, 3)
hm = bpy.data.meshes.new("hair_mesh"); hm.from_pydata(V.tolist(), [], F.tolist()); hm.update()
ca = hm.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set("color", np.hstack([colv, np.ones((len(colv), 1))]).astype(np.float32).ravel())
hm.color_attributes.active_color = ca; hm.color_attributes.render_color_index = 0
for p in hm.polygons: p.use_smooth = True
hm.materials.append(pmat("figure_hair", rough=0.42, vcol="Col"))
ho = bpy.data.objects.new("hair_mesh", hm); sc.collection.objects.link(ho); ho.parent = h.parent; ho.matrix_world = h.matrix_world.copy()
bpy.data.objects.remove(h); print("hair ribbons: strands", NSd, "tris", len(F) * 2)
# ---------------- прочее: материалы уже стандартные; имена — с приставкой figure_
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    for i, m in enumerate(o.data.materials):
        if m and not m.name.startswith("figure_"): m.name = "figure_" + m.name
tris = 0
for o in bpy.data.objects:
    if o.type == 'MESH': o.hide_render = False; o.hide_set(False)
CHAIR = os.environ.get("EXP_CHAIR", "/home/user/my-project/game/assets/models/props/dispatch_chair_figure.glb"); os.makedirs(os.path.dirname(CHAIR), exist_ok=True)
kw = dict(export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_normals=True, export_materials='EXPORT',
          export_image_format='AUTO', export_skins=False, export_animations=False, export_morph=False, export_cameras=False, export_lights=False)
def export(path, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    try: bpy.ops.export_scene.gltf(filepath=path, export_vertex_color='MATERIAL', **kw)
    except TypeError: bpy.ops.export_scene.gltf(filepath=path, export_colors=True, **kw)
    print("EXPORT_OK", path, os.path.getsize(path) // 1024, "KB")
if RIGPREP:
    bpy.ops.wm.save_as_mainfile(filepath=S + RIGPREP); print("RIGPREP_OK", RIGPREP); sys.exit(0)
# кресло — отдельным файлом (в нём нет лица, оно хранится в репозитории); фигура — в папке лиц (в репозиторий не попадает)
export(CHAIR, [bpy.data.objects["chair"]])
export(OUT, [o for o in bpy.data.objects if o.name != "chair" and (o.type == 'MESH' or o.name == "Figure")])
bpy.ops.wm.save_as_mainfile(filepath=S + "nw/figure_sit_game.blend")
print("EXPORT_OK", OUT, os.path.getsize(OUT) // 1024, "KB")
