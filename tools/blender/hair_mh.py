"""Мужские короткие стрижки MakeHuman (CC0, системный пакет ассетов: hair/short01…04) → game/assets/hair/<имя>.glb.
Причёска сажается на анатомическую голову MakeHuman (мужской морф, как у тел игры) по файлу посадки .mhclo
(три опорные вершины базовой сетки + смещение, масштаб по опорным размерам), затем переводится в систему координат голов
игры: начало — центр черепа на высоте зрачков (точка привязки головы, см. body_mh.build_rig, кость «eyes»), +Y вверх,
+Z — лицо (glTF). В игре причёска подгоняется под голову персонажа по размерам черепа (ширина, высота свода, глубина) —
опорные размеры головы MakeHuman пишутся в hair_ref.json.
Запуск: PYTHONPATH=<bpy> python3 hair_mh.py <папка с hair/ из makehuman_system_assets_cc0.zip>"""
import sys, os, json, math
import bpy, bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import body_mh as BM

OUT = os.path.join(HERE, "../../game/assets/hair")
NAMES = ["short01", "short02", "short03", "short04"]
NAMES_F = ["long01", "bob02"]                 # женские: длинные (Лиза), удлинённое каре (Сабина)

def mh_coords(fem=False):
    """Вершины базовой сетки MakeHuman с морфом пола (в единицах MakeHuman) и перевод в метры игры."""
    V, VT, F = BM.load_obj()
    sex = "female" if fem else "male"
    for nm, w in (("asian-%s-young" % sex, 0.5), ("caucasian-%s-young" % sex, 0.5)):
        for i, d in BM.load_target(nm).items():
            V[i][0] += d[0] * w; V[i][1] += d[1] * w; V[i][2] += d[2] * w
    P, VT2, F2, groups, J, k = BM.shaped(fem)
    ground = min(v[1] for i, v in enumerate(V) if i in groups["body"])
    to_game = lambda x, y, z: Vector((x * 0.1 * k, -z * 0.1 * k, (y - ground) * 0.1 * k))
    return V, P, groups, J, to_game

def fit(name, src, V, to_game):
    """Посадка по .mhclo: позиция = Σ вес·опорная вершина + смещение·масштаб (масштаб — по опорным расстояниям)."""
    lines = open(os.path.join(src, name, name + ".mhclo"), encoding="utf-8", errors="ignore").read().splitlines()
    sc = {}; refs = []; in_verts = False
    for ln in lines:
        p = ln.split()
        if not p or p[0].startswith("#"): continue
        if p[0] in ("x_scale", "y_scale", "z_scale"):
            a, b, d = int(p[1]), int(p[2]), float(p[3]); ax = "xyz".index(p[0][0])
            sc[ax] = abs(V[a][ax] - V[b][ax]) / d
        elif p[0] == "verts": in_verts = True
        elif p[0] == "delete_verts": in_verts = False
        elif in_verts:
            try: nums = [float(x) for x in p]
            except ValueError: continue                  # служебные строки между «verts» и ссылками (material, …)
            if len(nums) == 9: refs.append(nums)
            elif len(nums) == 1: refs.append([nums[0], nums[0], nums[0], 1, 0, 0, 0, 0, 0])
    out = []
    for r in refs:
        i1, i2, i3 = int(r[0]), int(r[1]), int(r[2]); w1, w2, w3 = r[3], r[4], r[5]
        x = w1 * V[i1][0] + w2 * V[i2][0] + w3 * V[i3][0] + r[6] * sc.get(0, 1.0)
        y = w1 * V[i1][1] + w2 * V[i2][1] + w3 * V[i3][1] + r[7] * sc.get(1, 1.0)
        z = w1 * V[i1][2] + w2 * V[i2][2] + w3 * V[i3][2] + r[8] * sc.get(2, 1.0)
        out.append(to_game(x, y, z))
    return out

def load_hair_obj(path):
    vs = []; vts = []; faces = []
    for ln in open(path, encoding="utf-8", errors="ignore"):
        if ln.startswith("v "): vs.append(1)
        elif ln.startswith("vt "): vts.append([float(x) for x in ln.split()[1:3]])
        elif ln.startswith("f "):
            faces.append([(int(t.split("/")[0]) - 1, int(t.split("/")[1]) - 1 if "/" in t and t.split("/")[1] else -1) for t in ln.split()[1:]])
    return len(vs), vts, faces

if __name__ == "__main__":
    src = [a for a in sys.argv[1:] if not a.startswith("--")][0]
    fem = "female" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    V, P, groups, J, to_game = mh_coords(fem)
    eye = (J["l-eye"] + J["r-eye"]) * 0.5
    anchor = Vector((0.0, (J["neck"].y + J["head"].y) * 0.5 - 0.029, eye.z))
    # опорные размеры головы MakeHuman (в осях игры относительно точки привязки): по вершинам головы выше подбородка
    hv = [P[i] - anchor for i in groups["body"] if P[i].z > eye.z - 0.06]
    up = [v for v in hv if v.z > 0.04]                                 # свод черепа (выше ушей)
    ref = {"half_w": max(abs(v.x) for v in up), "top": max(v.z for v in hv), "back": max(v.y for v in hv if v.z > -0.02)}
    json.dump(ref, open(os.path.join(OUT, "hair_ref_f.json" if fem else "hair_ref.json"), "w"), indent=1)
    print("голова MakeHuman:", {k: round(v, 3) for k, v in ref.items()})
    for name in (NAMES_F if fem else NAMES):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        pos = fit(name, src, V, to_game)
        nv, vts, faces = load_hair_obj(os.path.join(src, name, name + ".obj"))
        if nv != len(pos): print("!", name, "вершин obj", nv, "посадка", len(pos)); continue
        bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
        bv = [bm.verts.new(p - anchor) for p in pos]
        for fc in faces:
            try: f = bm.faces.new([bv[i] for i, _ in fc])
            except ValueError: continue
            f.smooth = True
            for lp, (_, ti) in zip(f.loops, fc):
                if ti >= 0: lp[uvl].uv = vts[ti]
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        mt = bpy.data.materials.new("hair_" + name); mt.use_nodes = True
        nt = mt.node_tree; bsdf = nt.nodes.get("Principled BSDF")
        dif = [f for f in os.listdir(os.path.join(src, name)) if f.endswith("_diffuse.png")]
        if dif:
            im = bpy.data.images.load(os.path.join(src, name, dif[0])); tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = im
            nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"]); nt.links.new(tx.outputs["Alpha"], bsdf.inputs["Alpha"])
        nrm = [f for f in os.listdir(os.path.join(src, name)) if f.endswith("_normal.png")]
        if nrm:
            im2 = bpy.data.images.load(os.path.join(src, name, nrm[0])); im2.colorspace_settings.name = "Non-Color"
            t2 = nt.nodes.new("ShaderNodeTexImage"); t2.image = im2; nm_ = nt.nodes.new("ShaderNodeNormalMap")
            nt.links.new(t2.outputs["Color"], nm_.inputs["Color"]); nt.links.new(nm_.outputs["Normal"], bsdf.inputs["Normal"])
        bsdf.inputs["Roughness"].default_value = 0.55
        me.materials.append(mt)
        o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
        path = os.path.join(OUT, name + ".glb")
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True, export_image_format="AUTO")
        print("СТРИЖКА", name, "вершин", len(pos), "граней", len(me.polygons), os.path.getsize(path) // 1024, "КБ")
