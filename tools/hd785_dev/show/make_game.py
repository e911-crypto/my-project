"""Модель самосвала для игры из сцены с поднятым кузовом: python3 make_game.py <облегчённая копия.blend> <копия с колёсами-образцами.blend> <папка GLB>
Вход 1 — после raise_body.py → view_cull.py → view_lite.py (только видимые детали); кузов и цилиндры подъёма здесь возвращаются в опущенное положение.
Вход 2 — сцена, где лежат колёса-образцы (коллекции wheel_front / wheel_outer / wheel_inner в начале координат).
Части (каждая — свой GLB, сетки слиты по материалам, оси glTF = оси машины = оси Godot: x — влево, y — вверх, z — вперёд):
  v2_chassis — рама, агрегаты, кабина, палуба; v2_door — левая дверь кабины; v2_body — кузов с надписями; v2_hub_L / R — ступицы передних колёс
  (начало — центр колеса); v2_wheel_front / outer / inner — колёса; v2_rod / st2 / barrel _L / _R — цилиндры подъёма в опущенном положении.
v2_meta.json — ось шарнира кузова, проушины цилиндров, петля двери, число треугольников. 24.12.2026."""
import bpy, os, sys, re, math, json, time
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lite_mesh as LM
import glb_write as GW
from paint_lib import apply as paint, COLL
src, whl, out = sys.argv[1:4]; t0 = time.time(); os.makedirs(out, exist_ok=True); TOL = float(os.environ.get("TOL", "2.5")) / 1000

G2B = lambda x, y, z: Vector((x, -z, y)); B2G = lambda v: [round(v.x, 5), round(v.z, 5), round(-v.y, 5)]

def export(MESH, G, ORG, meta):
    """Запись частей: ближний уровень и два дальних. Надписи — отдельно, make_labels.py."""
    DST = [("", None, 0.0), ("_L1", 0.012, 0.030), ("_L2", 0.045, 0.120)]                                                                  # уровень: отклонение формы, м; детали мельче (наибольший размер) не рисуются
    for sfx, tol, small in DST[:1] if os.environ.get("NOLOD") else DST:
        if tol:
            bpy.context.view_layer.update(); big = {o.name: max(o.dimensions) for o in MESH}; kill = [o for o in MESH if big[o.name] < small]; MESH = [o for o in MESH if big[o.name] >= small]; bpy.data.batch_remove(kill)
            a, b = LM.run(MESH, tol, 0.03, prune=True); print("уровень %s: треугольников %.2f → %.2f млн, %.0f с" % (sfx, a / 1e6, b / 1e6, time.time() - t0), flush=True)
        for g in sorted(set(G[o.name] for o in MESH)):
            L = [o for o in MESH if G[o.name] == g]; org = Matrix.Translation(-ORG.get(g, Vector()))
            f = os.path.join(out, "hd785_v2_%s%s.glb" % (g, sfx)); n, k = GW.write(L, org, f, "v2_" + g); meta["tris"][g + sfx] = n
            print("%-12s деталей %5d, треуг. %8d, материалов %2d, %.1f МБ, %.0f с" % (g + sfx, len(L), n, k, os.path.getsize(f) / 1e6, time.time() - t0), flush=True)
    json.dump(meta, open(os.path.join(out, "hd785_v2_meta.json"), "w"), ensure_ascii=False, indent=1); print(json.dumps(meta, ensure_ascii=False)); print("DONE %.0f с" % (time.time() - t0))


if os.environ.get("FROM_LT"):                                                                                                          # только запись частей из сохранённой облегчённой сцены (KEEP_LT)
    bpy.ops.wm.open_mainfile(filepath=os.environ["FROM_LT"]); L = [o for o in bpy.data.objects if o.type == "MESH" and o.get("grp") and not (LM.FINE.search(o.name) and not o.name.startswith("int_"))]; bpy.context.view_layer.update()
    m = json.load(open(os.path.join(out, "hd785_v2_meta.json"))); m["tris"] = {}
    export(L, {o.name: o["grp"] for o in L}, {"hub_L": G2B(2.1625, 1.345, 2.85), "hub_R": G2B(-2.1625, 1.345, 2.85), "body": G2B(*m["piv"]), "door": G2B(*m["door"])}, m); sys.exit(0)
bpy.ops.wm.open_mainfile(filepath=src); bpy.context.preferences.filepaths.save_version = 0
for c in list(bpy.data.collections):                                                                                                   # в облегчённой копии эти коллекции пустые — имя освобождается для образцов
    if c.name in ("wheel_front", "wheel_outer", "wheel_inner"): assert not len(c.objects), c.name; c.name = "empty_" + c.name
with bpy.data.libraries.load(whl) as (s, d): d.collections = [c for c in s.collections if c in ("wheel_front", "wheel_outer", "wheel_inner")]
for c in d.collections: bpy.context.scene.collection.children.link(c); print("образец", c.name, len(c.objects), "%.0f с" % (time.time() - t0), flush=True)
bpy.data.batch_remove([o for o in bpy.data.objects if o.type == "MESH" and LM.FINE.search(o.name) and not o.name.startswith("int_")]); old = [o for o in bpy.data.collections["cab_int"].objects]                                    # салон — целиком (в копии только видимое снаружи), надписи — все: их видно вблизи (24.12.2026)
gone = {o.name for o in old}; bpy.data.batch_remove(old); FULL = []
with bpy.data.libraries.load(whl) as (s, d): cabn = [c for c in s.collections if c == "cab_int"]; d.collections = cabn
for c in d.collections:                                                                                                                # по одной не перевешиваем: link / unlink — 30 мс на деталь
    bpy.context.scene.collection.children.link(c)
    for o in c.objects: COLL[o.name] = "cab_int"; FULL.append(o)
LOW = {o.name for o in FULL}; print("салон целиком и надписи из полной сцены: %d деталей" % len(FULL), flush=True)
for c in bpy.data.collections:
    for o in c.objects: COLL.setdefault(o.name, c.name)
MESH = [o for o in bpy.data.objects if o.type == "MESH" and o.name in COLL]; bpy.context.view_layer.update(); print("деталей %d, %.0f с" % (len(MESH), time.time() - t0), flush=True)
cen = lambda o: sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8
ang = math.radians(48.0 + math.degrees(math.atan2(3.88 - 2.60, 1.00 + 5.29))); PIV = G2B(0, 2.88, -2.64); R = Matrix.Translation(PIV) @ Matrix.Rotation(-ang, 4, "X") @ Matrix.Translation(-PIV); Ri = R.inverted()
G = {o.name: None for o in MESH}; inbody = {o.name for o in bpy.data.collections["body"].all_objects}
UNITS = ("blk", "power_tx", "power_shafts", "exhaust")                                                                            # агрегаты и салон — отдельной частью: вдали не рисуются
ROD = ("707-61-13080", "707-36-18661", "707-44-18070", "01310-01216", "561-63-22770", "707-35-31300", "07000-55130", "581-63-22581")
ST2 = ("707-18-18031", "707-56-13740", "707-51-13730", "07179-13136", "07179-14146", "707-52-11321", "07155-01845"); EYES = {}
for sx in (1, -1):
    P = sorted((cen(o) for o in MESH if "569-63-22880@T3130" in o.name and (cen(o).x > 0) == (sx > 0)), key=lambda c: c.z)
    if len(P) != 2: print("втулки проушин в копии:", len(P)); P = [Vector((sx * E[0], E[1], E[2])) for E in json.loads(os.environ["EYES"])]
    b, t1 = P[0], P[1]; low = Ri @ t1; a1, a0 = (t1 - b).normalized(), (low - b).normalized(); ext = (t1 - b).length - (low - b).length; EYES["L" if sx > 0 else "R"] = (B2G(b), B2G(low))
    Rc = Matrix.Translation(b) @ a1.rotation_difference(a0).to_matrix().to_4x4() @ Matrix.Translation(-b)
    for o in MESH:
        if "T3130" not in o.name or o.name in LOW or (cen(o).x > 0) != (sx > 0): continue
        s = (cen(o) - b).dot(a1); pn = o.name.split("@")[1]
        g, d = ("rod", 0.0) if s < 0.125 or pn in ROD else (("st2", ext * 1.040 / 2.085) if pn in ST2 else ("barrel", ext))
        G[o.name] = g + ("_L" if sx > 0 else "_R"); o.matrix_world = Rc @ Matrix.Translation(-a1 * d) @ o.matrix_world
for o in MESH:
    if G[o.name]: continue
    cn = COLL.get(o.name, ""); c = cen(o)
    if o.name in inbody or "U0100-044001" in o.name or "T3110-094001" in o.name:
        G[o.name] = "body"
        if o.name in LOW: continue                                                                                                   # из полной сцены — уже в опущенном положении
        if o.name.startswith("plate@561-74-81620"):
            pin = R @ G2B((1 if c.x > 0 else -1) * 1.7505, 2.97, -2.78); o.matrix_world = Matrix.Translation(pin) @ Matrix.Rotation(-ang, 4, "X") @ Matrix.Translation(-pin) @ o.matrix_world
        o.matrix_world = Ri @ o.matrix_world
    elif cn in ("wheel_front", "wheel_outer", "wheel_inner"): G[o.name] = cn
    elif cn == "wheels": G[o.name] = "-"
    elif cn in ("front_brakes_L", "front_brakes_R"): G[o.name] = "hub" + cn[-2:]
    elif c.x > 1.9 and re.match(r"cab_door|int_door_c(ap|rank|up)", o.name): G[o.name] = "door"
    elif cn == "cab_int": G[o.name] = "cabin"
    elif cn in UNITS or cn.startswith(("pto_pump", "hyd_")): G[o.name] = "units"
    else: G[o.name] = "chassis"
bpy.context.view_layer.update(); print("группы %.0f с" % (time.time() - t0), flush=True); hinge = [cen(o) for o in MESH if G[o.name] == "door" and o.name.startswith("cab_door_hinge")]
proto = {o.name.split(".")[0].split("@")[0] for o in MESH if G[o.name].startswith("wheel_")}; extra = sorted({o.name.split(".")[0] for o in MESH if G[o.name] == "-" and o.name.split(".")[0].split("@")[0] not in proto}); print("в wheels, но не в образцах:", extra)
for o in MESH:                                                                                                                       # гайки обода стоят на ступицах, в образцах их нет
    if G[o.name] == "-" and o.name.split(".")[0].split("@")[0] not in proto: c = cen(o); G[o.name] = ("hub_L" if c.x > 0 else "hub_R") if -c.y > 1 else "chassis"
bpy.data.batch_remove([o for o in MESH if G[o.name] == "-"]); MESH = [o for o in bpy.data.objects if o.type == "MESH" and o.name in G]
for o in MESH: o.hide_render = False; o.hide_viewport = False; o.hide_set(False)
SH = {"wheel_front": G2B(0, 1.345, 2.85), "wheel_outer": G2B(0, 1.345, -2.10), "wheel_inner": G2B(0, 1.345, -2.10)}
for o in MESH:                                                                                                                       # палитра смотрит на коллекцию и место на машине: образцы красятся на своих местах
    if G[o.name] in SH:
        COLL[o.name] = "wheels"; o.data = o.data.copy() if o.data.users > 1 and G[o.name] == "wheel_front" else o.data; o.matrix_world = Matrix.Translation(SH[G[o.name]]) @ o.matrix_world
bpy.context.view_layer.update(); paint(bpy, MESH); FL = {}
def flat(c, r, m):
    k = (c, r, m)
    if k not in FL:
        q = bpy.data.materials.new("f%d" % len(FL)); q.use_nodes = True; n = q.node_tree.nodes["Principled BSDF"]; n.inputs["Base Color"].default_value = (*c, 1); n.inputs["Roughness"].default_value = r; n.inputs["Metallic"].default_value = m; FL[k] = q
    return FL[k]
from paint_lib import YEL
for me in {o.data for o in MESH}:                                                                                                     # рисунок узлами Blender в GLB не выгружается: диск — двумя красками по радиусу, соты радиаторов — средним цветом
    nm = me.materials[0].name if me.materials and me.materials[0] else ""; o = next(q for q in MESH if q.data is me) if nm.startswith(("rim_front", "core_fins")) else None
    if nm.startswith("rim_front"):
        M = Matrix.Translation(-SH["wheel_front"]) @ o.matrix_world; me.materials.clear(); me.materials.append(flat((0.045, 0.044, 0.042), 0.5, 0.0)); me.materials.append(flat(YEL, 0.5, 0.0))
        for f in me.polygons: q = M @ f.center; f.material_index = int(math.hypot(q.y, q.z) > 0.585)
    elif nm.startswith("core_fins"): c = (0.12, 0.12, 0.108) if o.name.startswith("aftercooler") else (0.042, 0.043, 0.045); me.materials.clear(); me.materials.append(flat(c, 0.55, 0.3))
for o in MESH:
    if G[o.name] in SH: o.matrix_world = Matrix.Translation(-SH[G[o.name]]) @ o.matrix_world
bpy.context.view_layer.update(); print("краска %.0f с" % (time.time() - t0), flush=True); a, b = LM.run(MESH, TOL, 0.02, prune=False); print("треугольников %.1f → %.2f млн, %.0f с" % (a / 1e6, b / 1e6, time.time() - t0), flush=True)
for o in MESH: o["grp"] = G[o.name]
if os.environ.get("KEEP_LT"): bpy.ops.wm.save_as_mainfile(filepath=os.environ["KEEP_LT"], compress=False, copy=True)
ORG = {"hub_L": G2B(2.1625, 1.345, 2.85), "hub_R": G2B(-2.1625, 1.345, 2.85), "body": PIV}
if hinge: ORG["door"] = Vector((sum(h.x for h in hinge) / len(hinge), sum(h.y for h in hinge) / len(hinge), 0))
meta = {"piv": B2G(PIV), "eyes": EYES, "door": B2G(ORG["door"]) if hinge else None, "tris": {}}
export(MESH, G, ORG, meta)
