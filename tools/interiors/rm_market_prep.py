"""Магазин: подготовка сканов еды — упрощённые сетки (кэш .npz) и снимки с прозрачным фоном для этикеток.
python3 rm_market_prep.py <папка сканов> <папка вывода> [--pics]"""
import sys, os, json, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, rlib
PH, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
# имя → граней после упрощения (на один предмет скана)
TR = dict(food_apple_01=300, food_lime_01=220, lemon=240, food_pears_asian_01=320, food_pomegranate_01=380, food_kiwi_01=200, food_avocado_01=240, bananas=2600, yellow_onion=260, sweet_potato=220, food_ginger_01=420, croissant=420, hamburger_buns=520, cardboard_box_01=1500, plastic_crate_02=2600, wall_clock=1600, multi_cleaner_5_litre=900, plastic_broom=1500, dustpan=900, WetFloorSign_01=900, potted_plant_02=9000)

def obj(P, UV, F):
    me = bpy.data.meshes.new("d"); me.from_pydata(P.tolist(), [], F.tolist()); u = me.uv_layers.new(name="u"); u.data.foreach_set("uv", UV[F.ravel()].astype('f4').ravel()); ob = bpy.data.objects.new("d", me); bpy.context.scene.collection.objects.link(ob); return ob

def dec(mi, P, N, UV, F, nd, n):
    ob = obj(P, UV, F); me = ob.data; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bm.to_mesh(me); bm.free(); me.shade_smooth()
    md = ob.modifiers.new("d", 'DECIMATE'); md.ratio = min(1.0, n / max(len(me.polygons), 1)); e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); m.calc_loop_triangles(); nl = len(m.loops)
    lv = np.empty(nl, 'i4'); m.loops.foreach_get("vertex_index", lv); co = np.empty(len(m.vertices) * 3, 'f4'); m.vertices.foreach_get("co", co); no = np.empty(nl * 3, 'f4'); m.corner_normals.foreach_get("vector", no); u = np.empty(nl * 2, 'f4'); m.uv_layers[0].data.foreach_get("uv", u); tr = np.empty(len(m.loop_triangles) * 3, 'i4'); m.loop_triangles.foreach_get("loops", tr)
    co = co.reshape(-1, 3)[lv]; key = np.round(np.hstack([co * 1e5, no.reshape(-1, 3) * 100, u.reshape(-1, 2) * 1e4])).astype('i8'); _, ix, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); r = (mi, co[ix].astype('f4'), no.reshape(-1, 3)[ix].astype('f4'), u.reshape(-1, 2)[ix].astype('f4'), inv.ravel()[tr].reshape(-1, 3).astype('i4'), nd)
    e.to_mesh_clear(); bpy.data.objects.remove(ob); return r

def pic(name, S, out, size=512, view=(0.55, 0.5, 1.0)):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; g = json.load(open(f"{PH}/{name}/{name}.gltf")); lo = np.min([s[1].min(0) for s in S], 0); hi = np.max([s[1].max(0) for s in S], 0); c = (lo + hi) / 2; r = np.linalg.norm(hi - lo) / 2
    for (mi, P, N, UV, F, nd) in S:
        Q = P - c; ob = obj(np.stack([Q[:, 0], -Q[:, 2], Q[:, 1]], 1), np.stack([UV[:, 0], 1 - UV[:, 1]], 1), F); ob.data.shade_smooth(); m = bpy.data.materials.new("m"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.42; t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(f"{PH}/{name}/" + g["images"][g["textures"][g["materials"][mi]["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]["uri"]); m.node_tree.links.new(t.outputs[0], b.inputs["Base Color"]); ob.data.materials.append(m)
    from mathutils import Vector
    d = Vector((view[0], -view[2], view[1])).normalized(); cam = bpy.data.cameras.new("c"); cam.lens = 85; o = bpy.data.objects.new("c", cam); o.location = d * r * 5.2; o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); sc.camera = o; cam.clip_start = 0.001
    for loc, e, s in (((-2, -2.5, 3.5), 90, 2.0), ((3, -1.5, 1.0), 26, 3.0), ((0, 3, 2), 40, 2.0)):
        l = bpy.data.lights.new("a", 'AREA'); l.energy = e * r * r; l.size = s * r; a = bpy.data.objects.new("a", l); a.location = Vector(loc) * r; a.rotation_euler = (-a.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(a)
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 20; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x = sc.render.resolution_y = size; sc.render.image_settings.color_mode = 'RGBA'; sc.render.threads_mode = 'FIXED'; sc.render.threads = 3; sc.render.filepath = out; bpy.ops.render.render(write_still=True)

names = [n for n in TR if os.path.exists(f"{PH}/{n}/{n}.gltf")]; store = {}
for n in names:
    bpy.ops.wm.read_factory_settings(use_empty=True); S = rlib.scan_load(PH, [n])[n]; t = sum(len(s[4]) for s in S); R = [dec(*s, max(8, TR[n] * len(s[4]) / t)) for s in S]
    lo = np.min([r[1].min(0) for r in R], 0); hi = np.max([r[1].max(0) for r in R], 0); print(n, "частей", len(R), "граней", t, "→", sum(len(r[4]) for r in R), "размер мм", ((hi - lo) * 1000).round().astype(int), "низ", round(float(lo[1]), 4), [(r[5], len(r[4])) for r in R][:6], flush=True); store[n] = R
import pickle; pickle.dump(store, open(OUT + "/scans.pkl", "wb"), 4)
if "--pics" in sys.argv:
    VW = dict(bananas=(0.2, 0.9, 0.9), croissant=(0.3, 0.9, 0.8), sweet_potato=(0.2, 0.8, 0.9))
    for n in ("food_apple_01", "food_lime_01", "lemon", "food_pears_asian_01", "food_pomegranate_01", "food_kiwi_01", "food_avocado_01", "bananas", "yellow_onion", "croissant", "hamburger_buns", "carrot_cake", "food_ginger_01", "sweet_potato"):
        if os.path.exists(f"{PH}/{n}/{n}.gltf"): pic(n, rlib.scan_load(PH, [n])[n], f"{OUT}/pic_{n}.png", 420, VW.get(n, (0.35, 0.45, 1.0)))
