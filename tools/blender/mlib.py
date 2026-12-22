import os
"""Библиотека построения моделей техники в Blender (bpy) для игры «Mining Industry Simulator».

Координаты задаются в системе Godot: x — влево (сторона кабины), y — вверх, z — вперёд (нос машины).
Внутри Blender: X = x, Y = -z, Z = y (так экспортёр glTF переводит модель обратно в систему Godot).
Все детали получают фаски, сглаживание по углу и затенение в стыках (запечённое в цвет вершин).
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix

def B(x, y, z):
    return Vector((x, -z, y))

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for c in list(bpy.data.collections): bpy.data.collections.remove(c)

_MATS = {}
def mat(name, color, rough=0.5, metal=0.0, emission=None, clearcoat=0.0):
    if name in _MATS:
        try:
            _MATS[name].name; return _MATS[name]
        except ReferenceError:                       # материал из ранее открытого файла: после open_mainfile ссылка мертва
            del _MATS[name]
            if name in bpy.data.materials:
                _MATS[name] = bpy.data.materials[name]; return _MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if clearcoat and "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = clearcoat
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 2.0
    m.diffuse_color = (*color, 1.0)
    _MATS[name] = m
    return m

def std_mats():
    return {
        "yellow": mat("paint_yellow", (0.91, 0.47, 0.0), 0.36, 0.0, clearcoat=0.3),   # Komatsu yellow sRGB(245,184,0) в линейном пространстве
        "yellow_worn": mat("paint_yellow_worn", (0.75, 0.38, 0.02), 0.55),
        "black": mat("paint_black", (0.025, 0.026, 0.028), 0.45),
        "steel": mat("steel_dark", (0.12, 0.12, 0.13), 0.55, 0.8),
        "steel_light": mat("steel_light", (0.55, 0.56, 0.58), 0.35, 0.9),
        "chrome": mat("chrome", (0.9, 0.9, 0.92), 0.08, 1.0),
        "bronze": mat("bronze", (0.55, 0.33, 0.10), 0.40, 0.9),              # бронзовые втулки скольжения
        "zinc": mat("zinc_plated", (0.62, 0.63, 0.62), 0.42, 0.55),          # оцинкованный крепёж (гайки колёс)
        "rubber": mat("rubber", (0.025, 0.025, 0.027), 0.88),
        "glass": mat("glass", (0.05, 0.08, 0.1), 0.04, 0.3),
        "grille": mat("grille_core", (0.02, 0.02, 0.022), 0.6, 0.5),
        "light": mat("lamp_lens", (0.95, 0.95, 0.9), 0.1, 0.0, emission=(1.0, 0.95, 0.85)),
        "tail": mat("tail_lens", (0.6, 0.03, 0.02), 0.2, 0.0, emission=(1.0, 0.05, 0.02)),
        "amber": mat("amber_lens", (0.9, 0.45, 0.02), 0.2, 0.0, emission=(1.0, 0.5, 0.0)),
        "red": mat("paint_red", (0.55, 0.03, 0.02), 0.4),
        "white": mat("paint_white", (0.85, 0.86, 0.86), 0.4),
        "hose": mat("hose", (0.02, 0.02, 0.02), 0.7),
        "plastic": mat("plastic_black", (0.035, 0.035, 0.04), 0.45),          # полиэтиленовая спиральная защита шлангов
    }

def _link(obj, coll):
    coll.objects.link(obj)
    return obj

def collection(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c

def _rot_matrix(rot):
    """Поворот в системе Godot (rx, ry, rz), порядок YXZ как Basis.from_euler → матрица Blender."""
    rx, ry, rz = rot
    Rx = Matrix.Rotation(rx, 4, 'X')        # ось X совпадает
    Ry = Matrix.Rotation(ry, 4, 'Z')        # ось Y Godot = Z Blender
    Rz = Matrix.Rotation(-rz, 4, 'Y')       # ось Z Godot = −Y Blender
    return Ry @ Rx @ Rz

_SCRATCH = "_mlib_scratch"

def _isolated(obj, fn):
    """Выполняет операторы Blender над одной деталью во вспомогательной сцене, где кроме неё ничего нет.
    В общей сцене каждый оператор пересчитывает зависимости всех объектов: при 4000 деталей одна новая деталь стоила
    0,58 с вместо 0,009 с (замер 15.12.2026), полная сборка самосвала не укладывалась в 40 минут. Результат тот же."""
    scr = bpy.data.scenes.get(_SCRATCH) or bpy.data.scenes.new(_SCRATCH)
    vl = scr.view_layers[0]
    scr.collection.objects.link(obj)
    vl.objects.active = obj; obj.select_set(True, view_layer=vl)
    try:
        with bpy.context.temp_override(scene=scr, view_layer=vl, object=obj, active_object=obj,
                                       selected_objects=[obj], selected_editable_objects=[obj]):
            fn()
            out = vl.objects.active or obj
    finally:
        for o in list(scr.collection.objects):
            scr.collection.objects.unlink(o)
    return out

def _finish(obj, coll, material, bevel=0.0, seg=2, smooth_angle=35.0, subdiv=0):
    obj.data.materials.append(material)
    if bevel > 0:
        m = obj.modifiers.new("bevel", 'BEVEL'); m.width = bevel; m.segments = seg; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(30)
        m.harden_normals = False
    if subdiv > 0:
        s = obj.modifiers.new("dense", 'SUBSURF'); s.subdivision_type = 'SIMPLE'; s.levels = subdiv; s.render_levels = subdiv
    def ops():
        for md in list(obj.modifiers):
            bpy.ops.object.modifier_apply(modifier=md.name)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(smooth_angle))
    _isolated(obj, ops)
    _link(obj, coll)
    return obj

def _mesh_obj(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return bpy.data.objects.new(name, me)

def _local_ry(a):
    """Поворот вокруг собственной оси Y Godot детали (после основного поворота)."""
    return Matrix.Rotation(a, 4, 'Z')

def box(coll, name, size, pos, material, rot=(0, 0, 0), bevel=0.03, seg=2, subdiv=0, taper=None, local_ry=0.0):
    """Параллелепипед size=(x,y,z) Godot. taper=(sx, sz) — сужение верха (для капотов, кабин)."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        x, yb, zb = v.co  # куб в Blender: X, Y(=−z), Z(=y)
        if taper and zb > 0: x *= taper[0]; yb *= taper[1]
        v.co = Vector((x * size[0], yb * size[2], zb * size[1]))
    obj = _mesh_obj(name, bm)
    obj.matrix_world = Matrix.Translation(B(*pos)) @ _rot_matrix(rot) @ _local_ry(local_ry)
    return _finish(obj, coll, material, bevel, seg, subdiv=subdiv)

def cyl(coll, name, r, length, pos, material, axis='x', seg=24, bevel=0.01, r2=None, rot=(0, 0, 0)):
    """Цилиндр вдоль оси Godot axis ('x','y','z'); r2 — радиус второго торца (конус)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r2 if r2 is not None else r, depth=length)
    obj = _mesh_obj(name, bm)
    # исходно ось — Z Blender (= y Godot)
    align = {'y': Matrix.Identity(4), 'x': Matrix.Rotation(math.pi / 2, 4, 'Y'), 'z': Matrix.Rotation(math.pi / 2, 4, 'X')}[axis]
    obj.matrix_world = Matrix.Translation(B(*pos)) @ _rot_matrix(rot) @ align
    return _finish(obj, coll, material, bevel, 2)

def sphere(coll, name, r, pos, material, scale=(1, 1, 1), seg=24):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    for v in bm.verts: v.co = Vector((v.co.x * scale[0], v.co.y * scale[2], v.co.z * scale[1]))
    obj = _mesh_obj(name, bm); obj.matrix_world = Matrix.Translation(B(*pos))
    return _finish(obj, coll, material, 0, smooth_angle=80)

def profile(coll, name, pts_zy, thickness, x, material, bevel=0.03, seg=2, rot=(0, 0, 0), origin=(0, 0, 0), subdiv=0):
    """Плоский контур в плоскости (z, y) Godot, выдавленный по X на thickness с центром x."""
    bm = bmesh.new()
    vs = [bm.verts.new(Vector((-thickness / 2, -z, y))) for (z, y) in pts_zy]
    f = bm.faces.new(vs)
    bmesh.ops.recalc_face_normals(bm, faces=[f])
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    verts = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=Vector((thickness, 0, 0)), verts=verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = _mesh_obj(name, bm)
    obj.matrix_world = Matrix.Translation(B(*origin)) @ _rot_matrix(rot) @ Matrix.Translation(Vector((x, 0, 0)))
    return _finish(obj, coll, material, bevel, seg, subdiv=subdiv)

def revolve(coll, name, pts_rx, pos, material, seg=48, smooth=60.0, rot=(0, 0, 0)):
    """Тело вращения вокруг оси X Godot: pts — (радиус, x)."""
    bm = bmesh.new(); rings = []
    for s in range(seg):
        a = 2 * math.pi * s / seg
        rings.append([bm.verts.new(Vector((x, -r * math.sin(a), r * math.cos(a)))) for (r, x) in pts_rx])
    for s in range(seg):
        A, Bv = rings[s], rings[(s + 1) % seg]
        for i in range(len(pts_rx) - 1):
            bm.faces.new((A[i], A[i + 1], Bv[i + 1], Bv[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = _mesh_obj(name, bm); obj.matrix_world = Matrix.Translation(B(*pos)) @ _rot_matrix(rot)
    return _finish(obj, coll, material, 0, smooth_angle=smooth)

def tube(coll, name, pts, radius, material, seg=10):
    """Труба (поручни, шланги) по точкам Godot."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (*B(*p), 1.0)
    cu.bevel_depth = radius; cu.bevel_resolution = max(1, seg // 4); cu.use_fill_caps = True
    ob = bpy.data.objects.new(name, cu)
    def ops():
        bpy.ops.object.convert(target='MESH')
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(60))
    ob = _isolated(ob, ops)
    ob.data.materials.append(material)
    _link(ob, coll)
    return ob

def cut(target, cutter):
    """Булев вырез (оконные проёмы, отверстия)."""
    m = target.modifiers.new("cut", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = cutter; m.solver = 'EXACT'
    bpy.context.view_layer.objects.active = target; target.select_set(True)
    bpy.ops.object.modifier_apply(modifier=m.name); target.select_set(False)
    bpy.data.objects.remove(cutter, do_unlink=True)

def text3d(coll, name, txt, size, pos, rot, material, depth=0.02):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = txt; cu.size = size; cu.extrude = depth; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    ob = bpy.data.objects.new(name, cu)
    ob.matrix_world = Matrix.Translation(B(*pos)) @ _rot_matrix(rot) @ Matrix.Rotation(math.pi / 2, 4, 'X')
    ob = _isolated(ob, lambda: bpy.ops.object.convert(target='MESH'))
    ob.data.materials.append(material)
    _link(ob, coll)
    return ob

def join(coll, name, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join(); objs[0].name = name
    return objs[0]

# ---------------- затенение в стыках и запылённость (в цвет вершин) ----------------
def bake_ao_and_dirt(coll, samples=24, dirt_height=1.6, dirt=(0.62, 0.52, 0.4), dirt_amount=0.55, seed_noise=True, objs=None, ao_floor=0.25):
    """Запекает Ambient Occlusion в цвет вершин и добавляет пыль/грязь снизу.
    Итоговый цвет вершин умножается на цвет материала в Godot.

    Запекание идёт ОДНИМ проходом по временной склейке всех деталей (15.12.2026): Blender запекает выбранные объекты по
    одному и для каждого заново готовит всю сцену, поэтому при ~10 тысячах деталей шасси запекание не заканчивалось за
    часы. Вершины склейки идут в порядке деталей, результат раскладывается обратно по смещениям. На время запекания сами
    детали скрыты от рендера (иначе склейка затенялась бы их же копиями); остальные объекты сцены затеняют как раньше."""
    import numpy as np
    scn = bpy.context.scene; scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = samples
    scn.render.bake.target = 'VERTEX_COLORS'
    objs = objs if objs is not None else [o for o in coll.objects if o.type == 'MESH']
    objs = [o for o in objs if o.type == 'MESH' and len(o.data.vertices)]
    if not objs: return
    for o in objs:
        if not o.data.color_attributes: o.data.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT')
        o.data.color_attributes.active_color = o.data.color_attributes[0]
    # --- временная склейка: вершины в порядке objs, в мировых координатах ---
    bm = bmesh.new(); counts = []
    for o in objs:
        tmp = o.data.copy(); tmp.transform(o.matrix_world)
        bm.from_mesh(tmp); counts.append(len(o.data.vertices)); bpy.data.meshes.remove(tmp)
    me = bpy.data.meshes.new("_ao_bake"); bm.to_mesh(me); bm.free()
    assert len(me.vertices) == sum(counts), "склейка для запекания: число вершин не сошлось"
    for old in list(me.color_attributes): me.color_attributes.remove(old)        # слои цвета деталей в склейку не нужны (иначе их два)
    me.color_attributes.new("AO", 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = me.color_attributes["AO"]
    me.materials.append(objs[0].data.materials[0] if objs[0].data.materials else bpy.data.materials.new("_ao_bake"))
    tob = bpy.data.objects.new("_ao_bake", me); scn.collection.objects.link(tob)
    hidden = [(o, o.hide_render) for o in objs]
    for o in objs: o.hide_render = True
    try:
        bpy.ops.object.select_all(action='DESELECT')
        tob.select_set(True); bpy.context.view_layer.objects.active = tob
        res = bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
        baked = np.empty(len(me.vertices) * 4, dtype=np.float32)
        me.color_attributes["AO"].data.foreach_get("color", baked)
        baked = baked.reshape(-1, 4)
        if os.environ.get("MLIB_BAKE_DEBUG"):
            print("BAKE_DBG", res, len(objs), "дет.,", len(me.vertices), "верш.; AO: среднее %.3f мин %.3f макс %.3f" % (baked[:, 0].mean(), baked[:, 0].min(), baked[:, 0].max()), flush=True)
    finally:
        for o, h in hidden: o.hide_render = h
        bpy.data.objects.remove(tob, do_unlink=True); bpy.data.meshes.remove(me)
    # --- раскладка по деталям + пыль снизу (то же правило, что раньше; шум — тем же зерном, но другим генератором) ---
    rnd = np.random.RandomState(7); dirt_c = np.array(dirt, dtype=np.float32); off = 0
    for o, n in zip(objs, counts):
        c0 = baked[off:off + n, 0]; off += n
        co = np.empty(n * 3, dtype=np.float32); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        mw = np.array(o.matrix_world, dtype=np.float32)
        y = co @ mw[2, :3] + mw[2, 3]                      # высота над грунтом (Z Blender)
        ao = c0 * (1.0 - ao_floor) + ao_floor              # не чернить полностью (ao_floor — нижняя граница затенения)
        k = np.clip(1.0 - y / dirt_height, 0.0, 1.0) ** 1.5 * dirt_amount
        k = k + (rnd.random_sample(n).astype(np.float32) - 0.5) * 0.08 * k
        col = np.ones((n, 4), dtype=np.float32)
        col[:, :3] = ao[:, None] * (1.0 - k[:, None] + k[:, None] * dirt_c[None, :])
        o.data.color_attributes[0].data.foreach_set("color", col.ravel())
        o.data.update()

def _g(v):
    """Blender → Godot: (x, y, z)_G = (x, z, −y)_B"""
    return (v[0], v[2], -v[1])

def write_parts(objs, path):
    """Габариты и выборка вершин каждой детали (для стенда проверки в игре) — в координатах Godot."""
    import json
    parts = []
    for o in objs:
        if o.type != 'MESH' or not o.data.vertices: continue
        bb = [_g(c) for c in o.bound_box]
        lo = [min(c[i] for c in bb) for i in range(3)]; hi = [max(c[i] for c in bb) for i in range(3)]
        M = o.matrix_world
        # базис Godot: столбцы = образы осей Godot X, Y, Z (Blender X, Z, −Y)
        cx = _g(M.to_3x3() @ Vector((1, 0, 0))); cy = _g(M.to_3x3() @ Vector((0, 0, 1))); cz = _g(M.to_3x3() @ Vector((0, -1, 0)))
        org = _g(M.translation)
        vs = o.data.vertices; step = max(1, len(vs) // 300)
        pts = []
        for i in range(0, len(vs), step):
            w = _g(M @ vs[i].co); pts += [round(w[0], 4), round(w[1], 4), round(w[2], 4)]
        parts.append({"name": o.name, "local": [round(x, 4) for x in lo + [hi[i] - lo[i] for i in range(3)]],
                      "xf": [round(x, 5) for x in list(cx) + list(cy) + list(cz) + list(org)], "pts": pts})
        if "mass" in o.keys(): parts[-1]["mass"] = round(float(o["mass"]), 3)      # вес детали, кг (детали каталога)
    with open(path, "w") as f: json.dump(parts, f)

def export_glb(coll, path):
    """Экспорт: детали склеиваются в одну сетку по материалам ещё в Blender (быстрая загрузка в игре);
    габариты деталей — в соседнем файле <имя>.glb.parts.json."""
    objs = [o for o in coll.objects if o.type == 'MESH']
    write_parts(objs, path + ".parts.json")
    bpy.ops.object.select_all(action='DESELECT')
    dup = []
    for o in objs:
        d = o.copy(); d.data = o.data.copy(); bpy.context.scene.collection.objects.link(d); dup.append(d)
    for d in dup: d.select_set(True)
    bpy.context.view_layer.objects.active = dup[0]
    if len(dup) > 1: bpy.ops.object.join()
    merged = bpy.context.view_layer.objects.active; merged.name = "merged"
    bpy.ops.object.select_all(action='DESELECT'); merged.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_apply=True,
                              export_vertex_color='ACTIVE', export_normals=True, export_materials='EXPORT', export_yup=True)
    bpy.data.objects.remove(merged, do_unlink=True)

def export_detail_glb(coll, path):
    """Выгрузка узла по деталям (для разборки в игре): каждая деталь каталога — отдельная сетка с именем pNNNN;
    рядом — ведомость <имя>.bom.json: [{"id", "tag", "pn" (номер детали по каталогу), "mass" (кг)}] в том же порядке.
    Объекты без номера каталога («@» нет в имени) идут с пустым pn — это геометрия соседних узлов."""
    import json, re
    objs = [o for o in coll.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    dup = []; bom = []
    for i, o in enumerate(objs):
        d = o.copy(); d.data = o.data.copy(); bpy.context.scene.collection.objects.link(d)
        nm = re.sub(r'\.\d+$', '', o.name); tag, _, pn = nm.partition('@')
        d.name = "p%04d" % i; d.data.name = d.name; dup.append(d)
        bom.append({"id": d.name, "tag": tag, "pn": pn, "mass": round(float(o["mass"]), 3) if "mass" in o.keys() else None})
    for d in dup: d.select_set(True)
    bpy.context.view_layer.objects.active = dup[0]
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_apply=True,
                              export_vertex_color='ACTIVE', export_normals=True, export_materials='EXPORT', export_yup=True)
    for d in dup: bpy.data.objects.remove(d, do_unlink=True)
    with open(path + ".bom.json", "w", encoding="utf-8") as f: json.dump(bom, f, ensure_ascii=False)

def use_vertex_colors_in_materials():
    """Для превью: цвет вершин (затенение, пыль) умножается на цвет материала — как в Godot."""
    for m in bpy.data.materials:
        if not m.use_nodes or m.get("vc_done"): continue
        nt = m.node_tree; bsdf = nt.nodes.get("Principled BSDF")
        if bsdf is None: continue
        vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Col"
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = 1.0
        mix.inputs[6].default_value = bsdf.inputs["Base Color"].default_value
        nt.links.new(vc.outputs[0], mix.inputs[7]); nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        m["vc_done"] = True

def preview(path, target=(0, 2.5, 0), cam=(14, 6, 16), res=(1280, 800), samples=48, ground=True, ortho=0.0):
    use_vertex_colors_in_materials()
    scn = bpy.context.scene
    if ground and "ground" not in bpy.data.objects:
        bpy.ops.mesh.primitive_plane_add(size=200); g = bpy.context.active_object; g.name = "ground"
        g.data.materials.append(mat("ground", (0.42, 0.37, 0.31), 0.95))
    world = bpy.data.worlds.new("w"); scn.world = world; world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    sky = world.node_tree.nodes.new("ShaderNodeTexSky")
    try: sky.sky_type = 'NISHITA'
    except Exception: pass
    world.node_tree.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.35
    if "sun" not in bpy.data.objects:
        sd = bpy.data.lights.new("sun", 'SUN'); sd.energy = 3.2; sd.angle = math.radians(2)
        so = bpy.data.objects.new("sun", sd); scn.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, math.radians(35))
    cd = bpy.data.cameras.new("cam"); cd.lens = 45
    if ortho: cd.type = 'ORTHO'; cd.ortho_scale = ortho
    co = bpy.data.objects.new("cam", cd); scn.collection.objects.link(co); scn.camera = co
    co.location = B(*cam)
    d = B(*target) - co.location; co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    scn.render.engine = 'CYCLES'; scn.cycles.samples = samples; scn.cycles.use_denoising = True
    scn.render.resolution_x, scn.render.resolution_y = res; scn.render.filepath = path
    scn.view_settings.view_transform = 'AgX'
    try: scn.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
    sb = os.environ.get("SAVEBLEND")
    if sb and not os.path.exists(sb): bpy.ops.wm.save_as_mainfile(filepath=sb, copy=True)   # сцена для быстрой подстройки ракурсов
    if os.environ.get("NORENDER"): return
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(co, do_unlink=True)

def plan(coll, name, pts_xz, y0, y1, material, bevel=0.04, seg=3, origin=(0, 0, 0)):
    """Контур в плане (x, z Godot), выдавленный по вертикали от y0 до y1."""
    bm = bmesh.new()
    vs = [bm.verts.new(Vector((x, -z, y0))) for (x, z) in pts_xz]
    f = bm.faces.new(vs); bmesh.ops.recalc_face_normals(bm, faces=[f])
    if f.normal.z > 0: f.normal_flip()
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    verts = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=Vector((0, 0, y1 - y0)), verts=verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = _mesh_obj(name, bm); obj.matrix_world = Matrix.Translation(B(*origin))
    return _finish(obj, coll, material, bevel, seg)

def rounded_rect(x0, z0, x1, z1, r, n=6):
    """Точки скруглённого прямоугольника в плане."""
    pts = []
    for (cx, cz, a0) in ((x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180), (x1 - r, z0 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n); pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return pts

def cylinder_between(coll, name, a, b, r, material, seg=16):
    return tube(coll, name, [a, b], r, material, seg=seg)

def loft(coll, name, rows, material, thickness=0.0, bevel=0.0, seg=2, smooth=30.0):
    """Поверхность по рядам точек Godot (все ряды одной длины), с толщиной (solidify по центру)."""
    bm = bmesh.new()
    vr = [[bm.verts.new(B(*p)) for p in row] for row in rows]
    for a, b in zip(vr[:-1], vr[1:]):
        for i in range(len(a) - 1):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = _mesh_obj(name, bm)
    if thickness > 0:
        s = obj.modifiers.new("thick", 'SOLIDIFY'); s.thickness = thickness; s.offset = 0.0; s.use_even_offset = True
    return _finish(obj, coll, material, bevel, seg, smooth_angle=smooth)

def clip_poly(pts, keep):
    """Обрезка многоугольника полуплоскостью: keep(p) -> знаковое расстояние (>=0 — оставить)."""
    out = []
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        da, db = keep(a), keep(b)
        if da >= 0: out.append(a)
        if (da >= 0) != (db >= 0):
            t = da / (da - db); out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out

def inset_poly(pts, d):
    """Смещение выпуклого многоугольника внутрь на d."""
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    sgn = 1 if area > 0 else -1
    lines = []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy)
        nx, ny = -dy / L * sgn, dx / L * sgn
        lines.append(((a[0] + nx * d, a[1] + ny * d), (dx, dy)))
    out = []
    for i in range(n):
        (p1, d1), (p2, d2) = lines[i - 1], lines[i]
        den = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(den) < 1e-9: out.append(p2); continue
        t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / den
        out.append((p1[0] + d1[0] * t, p1[1] + d1[1] * t))
    return out
