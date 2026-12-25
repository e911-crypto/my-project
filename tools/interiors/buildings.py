"""Здания промплощадки «Ёшлик-1» (Blender bpy) → game/assets/models/buildings/*.glb
Запуск:  python tools/blender/buildings.py -- <папка_превью> [имена зданий...]
Без имён собираются все здания (параллельно, JOBS процессов; по умолчанию 3).
Система координат Godot: x, y — вверх, z; y = 0 — грунт; начало координат — центр пятна застройки;
главный фасад со входом смотрит в −z. Геометрия: blib.py (помощники), bld_a.py, bld_b.py, bld_c.py."""
import sys, os, math, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['/tmp/buildings']
OUT = args[0]; NAMES = args[1:]
GAME = os.environ.get("BLD_OUT") or os.path.join(HERE, "..", "..", "game", "assets", "models", "buildings")
os.makedirs(OUT, exist_ok=True); os.makedirs(GAME, exist_ok=True)

# имя → (модуль, функция, [(суффикс превью, цель, камера)])
REG = {
    "abk": ("bld_a", "abk", [("", (0, 3, -3), (20, 9, -30)), ("_entry", (2, 2, -6), (7, 3.2, -16)), ("_end", (-12, 3, 0), (-26, 6, -14))]),
    "dispatch": ("bld_a", "dispatch", [("", (0, 4.5, 0), (14, 8, -17)), ("_back", (0, 5, 0), (-12, 9, 14))]),
    "canteen": ("bld_a", "canteen", [("", (-1, 2, -3), (-13, 6, -22)), ("_hall", (-5, 1.5, -2), (-7.5, 2.0, -11)), ("_back", (4, 2, 5), (16, 7, 20))]),
    "module_living": ("bld_a", "module_living", [("", (0, 1.4, 0), (5, 2.6, -7.5)), ("_back", (0, 1.4, 0), (-6, 3, 6))]),
    "module_sanitary": ("bld_a", "module_sanitary", [("", (0, 1.4, 0), (-5, 2.6, -7.5))]),
    "rmu": ("bld_b", "rmu", [("", (0, 4.5, -2), (22, 11, -34)), ("_inside", (0, 3.0, 4), (1.5, 3.2, -8.0)), ("_inside2", (-6, 2.5, 5), (6, 5.5, -5)), ("_back", (0, 5, 0), (-24, 12, 30))]),
    "warehouse": ("bld_b", "warehouse", [("", (0, 3, -3), (20, 9, -32)), ("_inside", (4, 2.2, -3), (-5, 2.8, 4))]),
    "fuel_station": ("bld_c", "fuel_station", [("", (0, 5, 4), (34, 14, -38)), ("_island", (2, 2, 0), (12, 3.5, -12)), ("_tanks", (0, 2.5, 18), (-18, 8, 6))]),
    "wash": ("bld_c", "wash", [("", (1, 4, 0), (17, 8, -22)), ("_in", (0, 2.5, 0), (-3, 3.5, -12))]),
    "gate": ("bld_c", "gate", [("", (3.5, 1.5, 0), (12, 4.5, -11)), ("_booth", (0.5, 1.5, 0), (5.5, 2.4, -6))]),
    "bus_stop": ("bld_c", "bus_stop", [("", (0, 1.3, 0), (5.5, 2.6, -7))]),
    "smoking": ("bld_c", "smoking", [("", (0, 1.2, 0), (3.5, 2.2, -5))]),
    "room_living": ("bld_camp", "room_living_fn", [("", (0, 1.4, 0), (-6.5, 2.4, -1.5)), ("_in", (1.5, 1.2, 0), (-2.6, 1.75, 0.3))]),
    "room_wc_m": ("bld_camp", "room_wc_m", [("", (0, 1.4, 0), (-6.5, 2.4, -1.5)), ("_in", (1.5, 1.2, 0), (-2.6, 1.75, 0.3))]),
    "room_wc_f": ("bld_camp", "room_wc_f", [("", (0, 1.4, 0), (-6.5, 2.4, -1.5)), ("_in", (1.5, 1.2, 0), (-2.6, 1.75, 0.3))]),
    "room_shower_m": ("bld_camp", "room_shower_m", [("", (0, 1.4, 0), (-6.5, 2.4, -1.5)), ("_in", (1.5, 1.2, 0), (-2.6, 1.75, 0.3))]),
    "room_shower_f": ("bld_camp", "room_shower_f", [("", (0, 1.4, 0), (-6.5, 2.4, -1.5)), ("_in", (1.5, 1.2, 0), (-2.6, 1.75, 0.3))]),
    "room_laundry": ("bld_camp", "room_laundry_fn", [("", (0, 1.4, 0), (-6.5, 2.4, -1.5)), ("_in", (1.5, 1.2, 0), (-2.6, 1.75, 0.3))]),
    "deco_ficus": ("bld_camp", "deco_ficus", [("", (0, 0.9, 0), (2.2, 1.5, -2.6))]),
    "deco_plant_stand": ("bld_camp", "deco_plant_stand", [("", (0, 0.9, 0), (2.2, 1.5, -2.6))]),
    "deco_bench": ("bld_camp", "deco_bench", [("", (0, 0.9, 0), (2.2, 1.5, -2.6))]),
    "deco_board": ("bld_camp", "deco_board", [("", (0, 0.9, 0), (2.2, 1.5, -2.6))]),
    "deco_cooler": ("bld_camp", "deco_cooler", [("", (0, 0.9, 0), (2.2, 1.5, -2.6))]),
    "deco_shoerack": ("bld_camp", "deco_shoerack", [("", (0, 0.9, 0), (2.2, 1.5, -2.6))]),
    "deco_frame": ("bld_camp", "deco_frame", [("", (0, 0.9, 0), (2.2, 1.5, -2.6))]),
}

def export_doors(name):
    """Створки дверей: по одному объекту «dleaf_<n>» на створку, начало координат — на оси петли (в игре створка вращается вокруг неё)."""
    import bpy, blib
    from mathutils import Matrix
    from blib import B
    path = os.path.join(GAME, name + "_doors.glb")
    if not blib.DOORS:
        if os.path.exists(path): os.remove(path)
        return
    bpy.ops.object.select_all(action='DESELECT'); out = []
    for i, d in enumerate(blib.DOORS):
        objs = [o for o in d["coll"].objects if o.type == 'MESH']
        if not objs: continue
        dup = []
        for o in objs:
            c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); dup.append(c)
        bpy.ops.object.select_all(action='DESELECT')
        for c in dup: c.select_set(True)
        bpy.context.view_layer.objects.active = dup[0]
        if len(dup) > 1: bpy.ops.object.join()
        j = bpy.context.view_layer.objects.active; j.name = "dleaf_%d" % i
        h = B(*d["hinge"])
        j.data.transform(Matrix.Translation(-h)); j.location = h
        out.append(j)
    bpy.ops.object.select_all(action='DESELECT')
    for o in out: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_apply=True,
                              export_vertex_color='ACTIVE', export_normals=True, export_materials='EXPORT', export_yup=True)
    for o in out: bpy.data.objects.remove(o, do_unlink=True)
    print("DOORS", name, len(out), flush=True)

def run(name):
    import bpy, importlib
    from mathutils import Matrix
    import blib
    from blib import setup, Geo, collection, bake, add_sun, export_glb, render_view, B
    modn, fn, views = REG[name]
    setup()
    blib.DOOR_SEP[0] = True; blib.DOORS.clear(); blib.LIGHTS.clear(); blib.OPENINGS.clear()
    C = collection(name); G = Geo(C)
    extra = getattr(importlib.import_module(modn), fn)(G, C) or {}
    import bld_int; bld_int.flush_skirting()      # плинтусы — когда известны все проёмы, в том числе наружные двери
    G.done()
    door_objs = []
    for d in blib.DOORS: door_objs += d["geo"].done()
    parts = extra.get("parts", {}) if isinstance(extra, dict) else {}   # отдельные glb: имя → (коллекция, точка установки)
    moved = []
    for pn, (pc, pos) in parts.items():
        for o in pc.objects:
            o.matrix_world = Matrix.Translation(B(*pos)) @ o.matrix_world; moved.append((o, pos))
    AO = int(os.environ.get("AO_SAMPLES", "8"))
    bake(C, [o for o, _ in moved] + door_objs, samples=AO)
    for o, pos in moved: o.matrix_world = Matrix.Translation(-B(*pos)) @ o.matrix_world
    export_glb(C, os.path.join(GAME, name + ".glb"))
    for pn, (pc, pos) in parts.items(): export_glb(pc, os.path.join(GAME, pn + ".glb"))
    export_doors(name)
    import json
    lp = os.path.join(GAME, name + ".lights.json")
    if blib.LIGHTS: json.dump([[round(v, 3) for v in p] for p in blib.LIGHTS], open(lp, "w"))
    elif os.path.exists(lp): os.remove(lp)
    nv = sum(len(o.data.vertices) for o in C.objects if o.type == 'MESH')
    print("EXPORT OK", name, "objects", len(C.objects), "verts", nv, flush=True)
    if os.environ.get("PREVIEW", "1") == "1":
        for o, pos in moved: o.matrix_world = Matrix.Translation(B(*pos)) @ o.matrix_world
        s = int(os.environ.get("PREVIEW_SAMPLES", "16"))
        only = os.environ.get("VIEWS")
        for (suf, tg, cam) in views:
            if only is not None and suf not in only.split(","): continue
            render_view(os.path.join(OUT, name + suf + ".png"), tg, cam, samples=s)
        print("PREVIEW OK", name, flush=True)

if __name__ == "__main__":
    if len(NAMES) == 1:
        run(NAMES[0])
    else:
        names = NAMES or list(REG)
        jobs = int(os.environ.get("JOBS", "3")); procs = []; fail = []
        def wait_one():
            n, p, lf = procs.pop(0); p.wait(); lf.close()
            if p.returncode != 0: fail.append(n)
            print("done" if p.returncode == 0 else "FAILED", n, flush=True)
        for n in names:
            if len(procs) >= jobs: wait_one()
            lf = open(os.path.join(OUT, n + ".log"), "w")
            procs.append((n, subprocess.Popen([sys.executable, os.path.abspath(__file__), "--", OUT, n], stdout=lf, stderr=subprocess.STDOUT), lf))
        while procs: wait_one()
        print("ALL DONE" if not fail else "FAILED: " + ", ".join(fail))
        sys.exit(1 if fail else 0)
