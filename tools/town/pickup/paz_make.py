"""ПАЗ-3205, шаг 2: части для игры. Узлы: body, salon, door_a, door_b, door_drv, wheel_f, wheel_r; материалы — короткие имена, цвета задаёт scripts/models/paz.gd"""
import bpy, sys, re, numpy as np
from mathutils import Vector, Matrix
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); OUT = sys.argv[2]
MAT = {"Body_color_new": "body", "Body_color_new.001": "body", "Body_variation_new": "body", "Grey_mat_bumper_new": "bumper", "Vstavki_grey": "bumper", "Glass": "glass", "Black_resina": "rubber", "Black_metall": "black", "Black_metall.001": "black", "Black_color": "black", "Obsiwka": "wall",
       "Potolok": "ceil", "Floor": "lino", "Panel_new": "dash", "Sit_leather_new": "seat", "Sit_leather_new_top": "seat2", "White_metall_tube_sit": "tubes", "Yellow_color": "rail", "White_mat": "alu", "Orange_light": "olens", "Stoparik": "rlens", "Fari_new2": "wlens", "Fari_new": "chrome",
       "Diski_new": "rim", "Grey_metall": "steel", "Wheels_new": "tyre", "Pattern_wheels_new": "tyre", "Metall": "chassis", "Dark_metall": "chassis", "Light_metall": "steel", "Rust_light": "exhaust", "material": "chassis", "Cylinder.003__0": "bright"}
SALON = {"seat", "seat2", "tubes", "rail", "lino", "ceil", "dash", "wall"}
DROP = {"Plane.109", "Plane.118", "Plane.119", "Circle.008", "Circle.009", "Circle.010", "Cylinder.086", "Cylinder.087", "Cylinder.088", "Cylinder.089", "Cylinder.085", "Body_.097", "Body_.090", "Body_.092", "Body_.111", "Cube.005", "Cylinder.068", "Cylinder.091", "Plane.108", "Plane.117", "Body_.076", "Body_.087", "Plane.104", "Plane.115", "Plane.116", "Body_.077", "Plane.181", "Body_.131", "Body_.129", "Body_.130", "Body_.132", "Body_.133", "Body_.118", "Cylinder.084", "Cylinder.090", "Cylinder.093", "Plane.106", "Plane.176", "Boolean_windows.010", "Boolean_windows.017", "Plane.178", "Plane.180"} | {f"Body_.{i}" for i in range(121, 129)} | {f"Plane.{i}" for i in range(124, 176)}      # щётки и фары строятся в игре: щётки ходят, фара — отражатель под стеклом
import bmesh
FI = np.load("front_in.npz"); ZC = 2.4955
def cut(o):      # маску строит paz_front.py: у модели остаётся всё позади шва
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, -ZC, 0), plane_no=(0, -1, 0), clear_outer=True); b.to_mesh(o.data); b.free()
def clamp(o, d=.045):      # торпедо, кожух и потолок — внутрь новой маски
    P = np.array([v.co for v in o.data.vertices]); x, z, y = P[:, 0].copy(), -P[:, 1].copy(), P[:, 2]; k = (z > 2.30) & (y > .76); fi = np.clip((y - FI["yy"][0]) / (FI["yy"][1] - FI["yy"][0]), 0, 86).round().astype(int)
    X = np.where(x > 0, FI["XI"][fi, 0], FI["XI"][fi, 1]) - d; x2 = np.where(k, np.clip(x, -X, X), x); fj = np.clip((x2 + 1.2) / (FI["xx"][1] - FI["xx"][0]), 0, 95.999); j = fj.astype(int); w = fj - j; lim = FI["ZI"][fi, j] * (1 - w) + FI["ZI"][fi, j + 1] * w - d; z2 = np.where(k, np.minimum(z, lim), z)
    n = int(((abs(x2 - x) > 1e-4) | (abs(z2 - z) > 1e-4)).sum()); P[:, 0], P[:, 1] = x2, -z2; o.data.vertices.foreach_set("co", P.ravel()); o.data.update(); print("внутрь маски:", o.name, n, "вершин из", len(P))
grp = {}
for o in list(bpy.context.scene.objects):
    n = o.name[2:]; base = re.match(r"^(.*?\.\d+)_", n); base = base.group(1) if base else n; m = o.data.materials[0].name; k = MAT.get(m)
    if k is None: print("НЕТ МАТЕРИАЛА", m, n); k = "black"
    P = np.array([v.co for v in o.data.vertices]); lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2
    if base in DROP or k in ("seat", "seat2", "tubes", "rail"): g = None      # салон строит paz_salon.py
    elif base == "Cylinder.065": g = "wheel_f"
    elif base in ("Wheel.026", "Wheel.016"): g = "wheel_r"
    elif base.startswith("Wheel."): g = None
    elif base in ("Door.014", "Door.017", "Door.019", "Door.021"): g = None
    elif base in ("Door.015", "Door.018", "Door.020", "Door.022"): g = None
    elif base in ("Plane.110", "Plane.111", "Plane.112", "Plane.114"): g = None
    elif k in ("chassis", "exhaust", "steel", "black", "rubber") and hi[2] <= .72 and max(abs(lo[0]), abs(hi[0])) < 1.10: g = "body"      # от модели — рама, мосты, рессоры, валы; кузов строит paz_body.py
    else: g = None
    if base == "Body_.092" : print("лобовое", lo, hi)
    if g and base in ("Body_.075", "Body_.114", "Body_.116", "Body_.137", "Body_.138") and k != "ceil": cut(o)
    if g and (base in ("Body_.129", "Body_.130", "Body_.131", "Body_.118", "Body_.132", "Body_.133") or k == "ceil") and lo[1] < -2.30: clamp(o)
    if g and base in ("Body_.129", "Body_.130"):
        from mathutils.bvhtree import BVHTree
        T = BVHTree.FromPolygons([v.co for v in o.data.vertices], [tuple(q.vertices) for q in o.data.polygons]); 
        for x in (-1.0, -.6, -.4, 0, .3, .5, .8, 1.0): print(base, "верх при x", x, [(z, None if (h := T.ray_cast(Vector((x, -z, 2.2)), Vector((0, 0, -1))))[0] is None else round(h[0].z, 3)) for z in (1.80, 2.0, 2.3, 2.5, 2.6, 2.65, 2.7, 2.75, 2.8, 2.85, 2.9)])
        for x in (-.4, 0, .3, .5, .8, 1.0): print(base, "лицо при x", x, [(y, None if (h := T.ray_cast(Vector((x, -1.0, y)), Vector((0, -1, 0))))[0] is None else round(-h[0].y, 3)) for y in (.85, 1.0, 1.2, 1.35, 1.45, 1.52, 1.56)])
    if base == "Body_.118" and k == "lino":      # колодец двери — свой, из рифлёного листа
        b = bmesh.new(); b.from_mesh(o.data); L = [f for f in b.faces if f.calc_center_median().z < .785 and f.calc_center_median().x < -.55 and .12 < -f.calc_center_median().y < 1.0]; print("ступени прежние, граней:", len(L)); bmesh.ops.delete(b, geom=L, context="FACES"); b.to_mesh(o.data); b.free()
    if g == "salon": print("  салон:", base, k, lo.round(2), hi.round(2))
    if g: grp.setdefault(g, []).append((o, k))
MM = {}
def mat(k):
    if k not in MM: MM[k] = bpy.data.materials.new("z_" + k); MM[k].use_nodes = True
    return MM[k]
ORG = {"wheel_f": None, "wheel_r": None}
def white(o):      # полосы на бортах и корме — в цвет кузова: чёрным остаётся только низ
    return o.name.startswith(("p_Body_.075_Grey_mat", "p_Body_.075_Dno"))
for g, L in grp.items():
    for o, k in L:
        o.data.materials.clear(); o.data.materials.append(mat(k)); o.data.polygons.foreach_set("material_index", np.zeros(len(o.data.polygons), np.int32))
        if white(o):
            o.data.materials.append(mat("body")); W = np.array([tuple(q.center) + tuple(q.normal) for q in o.data.polygons]); z = np.array([max(o.data.vertices[i].co.z for i in q.vertices) for q in o.data.polygons])
            hit = (z > 0.80) & (W[:, 1] > -2.86) & ((np.abs(W[:, 0]) > 1.09) | (W[:, 1] > 3.70)) & (W[:, 2] < 3.2) & (np.abs(W[:, 5]) < 0.8); o.data.polygons.foreach_set("material_index", hit.astype(np.int32)); print("перекрашено граней", int(hit.sum()), "из", len(z), o.name)
    if g.startswith("wheel"):
        P = np.concatenate([np.array([v.co for v in o.data.vertices]) for o, k in L if k == "tyre"]); c = (P.min(0) + P.max(0)) / 2; ORG[g] = c; print(g, "центр", c.round(4), "радиус", round(float(P[:, 2].max() - P[:, 2].min()) / 2, 4), "ширина", P[:, 0].min().round(3), P[:, 0].max().round(3))
    bpy.ops.object.select_all(action="DESELECT")
    for o, k in L: o.select_set(True)
    bpy.context.view_layer.objects.active = L[0][0]; bpy.ops.object.join(); a = bpy.context.view_layer.objects.active; a.name = g; a.data.name = g
    for l in list(a.data.uv_layers): a.data.uv_layers.remove(l)
    if g.startswith("wheel"): a.data.transform(Matrix.Translation(-Vector(ORG[g])))
    if g.startswith("door"):
        P = np.array([v.co for v in a.data.vertices]); print(g, P.min(0).round(3), P.max(0).round(3))
    print(g, len(a.data.polygons), [m.name for m in a.data.materials])
for o in list(bpy.context.scene.objects):
    if o.name not in grp: bpy.data.objects.remove(o)
for m in bpy.data.materials:
    if not m.name.startswith("z_"): bpy.data.materials.remove(m)
for k, m in MM.items(): m.name = k
bpy.ops.object.select_all(action="SELECT"); bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True, export_yup=True, export_texcoords=False, export_tangents=False, export_normals=True, export_apply=False)
