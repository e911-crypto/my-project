p='blib.py'; s=open(p).read()
def R(a,b):
    global s
    assert s.count(a)==1, a[:60]; s=s.replace(a,b)
R('''def door(G, ax, c, sg, u0, u1, v0, v1, m=None, leaves=1, glaz=None, name="door", fm=None, hside=1):
    """Дверь в проёме: коробка, полотно(а) утоплены, ручки, отбойная пластина. glaz: None | 'top' | 'full'."""''',
'''DOOR_SEP = [False]   # True — створки выносятся в отдельные сетки (<здание>_doors.glb) и открываются в игре
DOORS = []           # [{"geo": Geo, "coll": коллекция створки, "hinge": (x, y, z) в координатах Godot}]

def door(G, ax, c, sg, u0, u1, v0, v1, m=None, leaves=1, glaz=None, name="door", fm=None, hside=1):
    """Дверь в проёме: коробка, полотно(а) утоплены, ручки, отбойная пластина. glaz: None | 'top' | 'full'.
    При DOOR_SEP каждая створка строится в своей коллекции; петля — у края, противоположного ручке."""''')
R('''    for i in range(leaves):
        l0, l1 = a + lw * i + 0.006, a + lw * (i + 1) - 0.006
        nA, nB = c - sg * 0.06, c - sg * 0.11''','''    G0 = G
    for i in range(leaves):
        l0, l1 = a + lw * i + 0.006, a + lw * (i + 1) - 0.006
        nA, nB = c - sg * 0.06, c - sg * 0.11
        hs = hside if leaves == 1 else (1 if i == 0 else -1)
        G = G0
        if DOOR_SEP[0]:
            lc = collection("doorleaf_%d" % len(DOORS)); G = Geo(lc)
            hu_ = l0 if hs > 0 else l1                                   # петля — с противоположной ручке стороны
            DOORS.append({"geo": G, "coll": lc, "hinge": WP(ax, hu_, c - sg * 0.085, v0)})''')
R('''        # ручка-скоба
        hs = hside if leaves == 1 else (1 if i == 0 else -1)
        hu = l1 - 0.09 if hs > 0 else l0 + 0.09''','''        # ручка-скоба
        hu = l1 - 0.09 if hs > 0 else l0 + 0.09''')
open(p,'w').write(s)

p='buildings.py'; s=open(p).read()
R('''    setup()
    C = collection(name); G = Geo(C)
    extra = getattr(importlib.import_module(modn), fn)(G, C) or {}
    G.done()''','''    setup()
    blib.DOOR_SEP[0] = True; blib.DOORS.clear()
    C = collection(name); G = Geo(C)
    extra = getattr(importlib.import_module(modn), fn)(G, C) or {}
    G.done()
    door_objs = []
    for d in blib.DOORS: door_objs += d["geo"].done()''')
R('''    bake(C, [o for o, _ in moved], samples=AO)''','''    bake(C, [o for o, _ in moved] + door_objs, samples=AO)''')
R('''    for pn, (pc, pos) in parts.items(): export_glb(pc, os.path.join(GAME, pn + ".glb"))''','''    for pn, (pc, pos) in parts.items(): export_glb(pc, os.path.join(GAME, pn + ".glb"))
    export_doors(name)''')
R('''def run(name):''','''def export_doors(name):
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

def run(name):''')
open(p,'w').write(s)
print("OK")
