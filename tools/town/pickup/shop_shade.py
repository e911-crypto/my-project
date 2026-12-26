"""Тени предметов на полу цеха и глиняный вид поста: shop_shade.py <shop.glb> <job.json> <выход.png> [вид.png "x,y,z,tx,ty,tz,fov" …]"""
import sys, json, bpy, numpy as np, cv2, os, time
from mathutils import Matrix, Vector
shop, jf, out = sys.argv[1:4]; J = json.load(open(jf)); T0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; col = s.collection
G = lambda x, y, z: Vector((x, -z, y)); C4 = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))      # оси игры → оси Blender
def imp(f):
    a = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f); r = {}
    for o in list(set(bpy.data.objects) - a):
        if o.type == "MESH": r.setdefault((o.parent.name if o.parent and o.parent.type == "EMPTY" and o.name.split(".")[0] not in ("body",) else o.name).split(".")[0], []).append((o.data, o.matrix_world.copy()))
        o.hide_render = True
    return r
def put(d, M):      # M — в осях игры
    for me, w in d: o = bpy.data.objects.new("i", me); col.objects.link(o); o.matrix_world = C4 @ M @ C4.inverted() @ w; o["use"] = 1
I = imp(shop)
for k, x, y, z, ry in J["items"]: put(I[k], Matrix.Translation((x, y, z)) @ Matrix.Rotation(np.radians(ry), 4, "Y"))
put(I["fix"], Matrix.Identity(4))
s.render.engine = "CYCLES"; s.cycles.samples = 96; s.cycles.use_denoising = False; s.view_settings.view_transform = "Standard"; s.render.threads_mode = "FIXED"; s.render.threads = 2
CL = dict(yel=(.62,.36,.02,.4), steel=(.42,.43,.45,.3), chrome=(.7,.7,.72,.2), rubber=(.03,.03,.03,.8), tyre=(.03,.03,.03,.8), red=(.4,.02,.02,.4), wood=(.45,.28,.13,.6), black=(.03,.03,.03,.5), cordo=(.65,.14,.01,.5), cordr=(.02,.02,.02,.5), hose=(.02,.07,.25,.4), grey=(.25,.26,.27,.5), lens=(.9,.9,.9,.2), white=(.65,.65,.6,.5), label=(.65,.65,.6,.5), card=(.38,.25,.13,.9), rust=(.12,.06,.03,.9), rag=(.36,.33,.28,.9), ragd=(.05,.08,.15,.9), galv=(.46,.48,.5,.4), oil=(.01,.01,.005,.05), saw=(.55,.38,.2,.9), bristle=(.05,.05,.05,.9), body=(.05,.09,.06,.3), glass=(.05,.07,.08,.05), blue=(.01,.08,.35,.4), bluep=(.03,.11,.3,.4), chassis=(.04,.04,.04,.6), discm=(.35,.34,.33,.35), rim=(.4,.41,.42,.35))
for m in bpy.data.materials:
    q = CL.get(m.name.split(".")[0], (.12, .12, .125, .6)); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); b = nt.nodes.new("ShaderNodeBsdfPrincipled"); o_ = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(b.outputs[0], o_.inputs[0]); b.inputs["Base Color"].default_value = (*q[:3], 1); b.inputs["Roughness"].default_value = q[3]
w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = .055
for x in (-9.5, -3.2, 3.1):
    for z in (-5.6, 0., 5.6): l = bpy.data.lights.new("l", "AREA"); l.shape = "RECTANGLE"; l.size = 1.2; l.size_y = .32; l.energy = 260; o = bpy.data.objects.new("l", l); o.location = G(x, 8.55, z); col.objects.link(o)
X = [-1.10, 3.80, -8.40, -0.70]; bpy.ops.mesh.primitive_plane_add(size=1); fl = bpy.context.object; fl.scale = (X[1] - X[0], X[3] - X[2], 1); fl.location = G((X[0] + X[1]) / 2, 0, (X[2] + X[3]) / 2); mf = bpy.data.materials.new("floor"); fl.data.materials.append(mf); mf.use_nodes = True; nt = mf.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.5, .5, .49, 1); b.inputs["Specular IOR Level"].default_value = 0
for i in range(5, len(sys.argv), 2):      # глиняные виды
    v = [float(q) for q in sys.argv[i].split(",")]; cd = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cd); col.objects.link(co); s.camera = co; cd.angle = np.radians(v[6]); cd.clip_start = .05; co.location = G(*v[:3]); co.rotation_euler = (G(*v[3:6]) - G(*v[:3])).to_track_quat("-Z", "Y").to_euler(); s.render.resolution_x = 1400; s.render.resolution_y = 860; s.cycles.samples = 40; s.view_settings.exposure = 1.1; s.render.filepath = sys.argv[i - 1]; bpy.ops.render.render(write_still=True); print("вид", sys.argv[i - 1], round(time.time() - T0))
if out != "-":
    def bake(n, spp):
        im = bpy.data.images.new("b%d" % n, n, int(n * (X[3] - X[2]) / (X[1] - X[0])), float_buffer=True); im.colorspace_settings.name = "Non-Color"; t = nt.nodes.new("ShaderNodeTexImage"); t.image = im; nt.nodes.active = t; s.cycles.samples = spp; bpy.ops.object.select_all(action="DESELECT"); fl.select_set(True); bpy.context.view_layer.objects.active = fl; bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=0); return np.array(im.pixels[:], "f4").reshape(im.size[1], im.size[0], 4)[..., 0]
    A = bake(1000, 120); print("тени", round(time.time() - T0))
    for o in s.objects:
        if o.get("use"): o.hide_render = True
    E = cv2.GaussianBlur(cv2.resize(bake(160, 500), (A.shape[1], A.shape[0]), interpolation=cv2.INTER_CUBIC), (0, 0), 40); K = np.clip(A / E, 0, 1); K = cv2.bilateralFilter(K.astype("f4"), 9, .09, 3); K = cv2.GaussianBlur(K, (0, 0), 1.2); al = 1 - K; al[al < .02] = 0
    h, w_ = al.shape; ex = np.minimum(np.minimum(np.arange(w_), w_ - 1 - np.arange(w_))[None], np.minimum(np.arange(h), h - 1 - np.arange(h))[:, None]) / 60.; al *= np.clip(ex, 0, 1); al = al[::-1]; I_ = np.zeros((h, w_, 4), "u1"); I_[..., 3] = np.clip(al * 255 + np.random.default_rng(1).uniform(0, 1, al.shape), 0, 250)
    cv2.imwrite(out, I_); J["shade"] = X; json.dump(J, open(jf, "w")); print("карта", al.min(), al.max(), al.mean(), round(time.time() - T0))
