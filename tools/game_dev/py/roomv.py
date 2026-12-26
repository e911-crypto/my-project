"""Глиняный вид помещения из выгрузки zz_shopchk: roomv.py <dump> <y среза потолка> [вид.png "x,y,z,tx,ty,tz,fov" …]; fov ≥ 200 — вид сверху, высота кадра fov−200 см"""
import sys, bpy, struct, numpy as np, zlib, colorsys
from mathutils import Vector
b = open(sys.argv[1], "rb").read(); o = 0; bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; ym = float(sys.argv[2])
CL = dict(oak_x=(.55,.38,.22), black=(.03,.03,.03), floor=(.45,.45,.45), wall=(.75,.75,.72), WH=(.85,.85,.85))
G = lambda x, y, z: (x, -z, y); cache = {}
while o < len(b):
    n = struct.unpack_from("<I", b, o)[0]; nm = b[o + 4:o + 4 + n].decode(); o += 4 + n; v, k = struct.unpack_from("<II", b, o); o += 8
    V = np.frombuffer(b, np.float32, v * 3, o).reshape(-1, 3); o += v * 12; I = np.frombuffer(b, np.int32, k, o).reshape(-1, 3); o += k * 4
    I = I[V[I][:, :, 1].min(1) < ym]; mt = nm.split("|")[1]
    if not len(I): continue
    u, J = np.unique(I, return_inverse=True); me = bpy.data.meshes.new(nm); P = V[u][:, [0, 2, 1]] * [1, -1, 1]; me.from_pydata(P.tolist(), [], J.reshape(-1, 3).tolist()); ob = bpy.data.objects.new(nm, me); s.collection.objects.link(ob)
    if mt not in cache:
        m = bpy.data.materials.new(mt); m.use_nodes = True; h = zlib.crc32(mt.encode()); c = CL.get(mt) or next((q for w, q in (("white", (.8,.8,.8)), ("oak", (.55,.38,.22)), ("black", (.03,.03,.03)), ("navy", (.05,.08,.2)), ("yellow", (.7,.5,.05)), ("steel", (.5,.5,.5)), ("chrome", (.6,.6,.6)), ("paper", (.85,.85,.8)), ("glass", (.6,.75,.8)), ("floor", (.4,.4,.42)), ("paint", (.6,.6,.58))) if w in mt), None) or colorsys.hsv_to_rgb((h % 997) / 997, .35, .55)
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*c, 1); m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .6; cache[mt] = m
    me.materials.append(cache[mt])
s.render.engine = "CYCLES"; s.cycles.samples = 40; s.cycles.use_denoising = False; s.view_settings.view_transform = "Standard"; s.render.threads_mode = "FIXED"; s.render.threads = 2
w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .9
for i in range(3, len(sys.argv), 2):
    v = [float(q) for q in sys.argv[i + 1].split(",")]; cd = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cd); s.collection.objects.link(co); s.camera = co; cd.clip_start = .03; co.location = G(*v[:3]); s.render.resolution_x = 1500; s.render.resolution_y = 900
    if v[6] >= 200: cd.type = "ORTHO"; cd.ortho_scale = (v[6] - 200) / 100; co.rotation_euler = (0, 0, 0)
    else: cd.angle = np.radians(v[6]); co.rotation_euler = (Vector(G(*v[3:6])) - Vector(G(*v[:3]))).to_track_quat("-Z", "Y").to_euler()
    s.render.filepath = sys.argv[i]; bpy.ops.render.render(write_still=True); print("вид", sys.argv[i])
