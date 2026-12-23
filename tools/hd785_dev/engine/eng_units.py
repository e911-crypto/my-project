"""Узлы двигателя SAA12V140E-3 отдельными файлами и сведение их в один двигатель (23.12.2026).

  python3 eng_units.py build <папка> [узел …]      — собрать узлы (каждый — свой процесс unit_build.py), файл <папка>/<узел>.blend
  python3 eng_units.py merge <папка> <eng.blend> [узел …]   — свести готовые узлы: коллекция на узел, оси двигателя, отверстия по заявкам (REQ узлов)
Узел правится и пересобирается один; полный двигатель сводится из готовых файлов, а не строится заново.
"""
import math
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))


def heads(c, M):
    import hd785_head as HH
    import hd785_valvetrain as HV
    return HH.build_heads(c, M, HV.lifts())


# узел: (функции, оси: "e" — двигателя, "m" — машины Blender)
UNITS = {
    "block": (["hd785_block.build_block"], "e"), "crank": (["hd785_crank.build_crank"], "e"), "piston": (["hd785_piston.build_piston"], "e"),
    "cam": (["hd785_camshaft.build_camshaft"], "e"), "heads": (["eng_units.heads"], "e"), "valvetrain": (["hd785_valvetrain.build_valvetrain"], "e"),
    "injector": (["hd785_injector.build_injectors"], "e"), "rails": (["hd785_fuel_rails.build"], "e"), "gears": (["hd785_geartrain.build_geartrain"], "e"),
    "flywheel": (["hd785_flywheel.build_flywheel"], "e"), "housing": (["hd785_housing.build_housing"], "e"), "pan": (["hd785_pan.build_pan"], "e"), "suction": (["hd785_eng_suction.build"], "e"),
    "damper": (["hd785_damper.build_damper"], "e"), "odamper": (["hd785_output_damper.build_damper"], "e"),
    "fsupport": (["hd785_frontsupport.build_front_support"], "e"), "intake": (["hd785_intake.build_intake"], "e"),
    "exh": (["hd785_exhaust.build_exhaust", "hd785_turbo.build_turbos", "hd785_turbo_oil.build_unit"], "e"), "tpipes": (["hd785_turbo_pipes.build"], "e"),
    "chargeair": (["hd785_chargeair.build_on_engine"], "e"), "oilpump": (["hd785_oilpump.build_pump"], "e"), "waterpump": (["hd785_waterpump.build_pump"], "e"),
    "thermostat": (["hd785_thermostat.build", "hd785_thermostat.build_rear"], "e"), "fandrive": (["hd785_fandrive.build"], "e"),
    "eng_water": (["hd785_eng_water.build"], "e"), "blockcov": (["hd785_eng_blockcov.build"], "e"), "exh_bracket": (["hd785_exh_bracket.build"], "e"),
    "alternator": (["hd785_el_altmount.build_alternator"], "m"), "starters": (["hd785_el_starter.build_starters"], "m"), "ecu": (["hd785_el_ecu.build_ecu"], "m"),
    "oilcooler": (["hd785_oilcooler.build"], "e"), "oilfilter": (["hd785_oilfilter.build"], "e"), "fuelblock": (["hd785_fuelblock.build"], "e"), "oilside": (["hd785_eng_oilside.build"], "e"),
    "pumpdrive": (["hd785_fuelpump.build_fuel_pumps", "hd785_eng_pumpdrive.build"], "e"),
    "injection": (["hd785_eng_injection.build"], "e"), "fuelsup": (["hd785_eng_fuelsup.build"], "e"), "spill": (["hd785_eng_spill.build"], "e"),
    "breather": (["hd785_eng_breather.build"], "e"), "shield": (["hd785_eng_shield.build"], "e"), "coolfilter": (["hd785_eng_coolfilter.build"], "e"),
    "heatsw": (["hd785_eng_heatsw.build"], "e"), "harness": (["hd785_eng_harness.build"], "e"), "outlets": (["hd785_eng_outlets.build"], "e"), "exhsens": (["hd785_eng_exhsens.build"], "e"), "pmclinic": (["hd785_eng_pmclinic.build"], "e"),
}


def build(folder, names):
    for n in names or UNITS:
        with open("%s/%s.log" % (folder, n), "w") as lg:
            subprocess.run([sys.executable, HERE + "/unit_build.py", "%s/%s.blend" % (folder, n)] + UNITS[n][0], stdout=lg, stderr=subprocess.STDOUT)
        t = [s for s in open("%s/%s.log" % (folder, n), errors="replace") if "ИТОГО" in s or "Error" in s]; print(n, t[-1].strip() if t else "НЕТ ИТОГА", flush=True)


def twins(sc):
    """Две одинаковые детали в одной точке (23.12.2026: шкив коленвала с болтами строился дважды, проверка касаний совпадающие тела не видит)."""
    import collections, numpy as np
    k = collections.defaultdict(list)
    for o in sc.objects:
        if o.type != "MESH" or not len(o.data.vertices): continue
        V = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", V); M = np.array(o.matrix_world)
        c = V.reshape(-1, 3).mean(0) @ M[:3, :3].T + M[:3, 3]; k[(o.name.split(".")[0], tuple(np.round(c / 0.0005).astype(int)))].append(o.name)
    bad = [v for v in k.values() if len(v) > 1]; print("СОВПАДАЮЩИЕ ДЕТАЛИ:", len(bad), bad[:6]); return bad


def merge(folder, out, names):
    import bpy
    import hd785_engine_pose as EP
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; Mi = EP.matrix().inverted(); N = 0; reqs = []
    for n in names or UNITS:
        f = "%s/%s.blend" % (folder, n)
        if not os.path.exists(f):
            print("НЕТ ФАЙЛА", n); continue
        c = bpy.data.collections.new(n); sc.collection.children.link(c)
        with bpy.data.libraries.load(f) as (s, d): d.objects = list(s.objects)
        for o in d.objects:
            if o is not None and o.type == "MESH": c.objects.link(o)
        bpy.context.view_layer.update()
        if UNITS.get(n, (0, "e"))[1] == "m":
            for o in c.objects: o.matrix_world = Mi @ o.matrix_world
        r = f[:-6] + ".req.json"; k = json.load(open(r)) if os.path.exists(r) else []; reqs += k; N += len(c.objects); print("%-12s %5d деталей, заявок %d" % (n, len(c.objects), len(k)))
    bpy.context.view_layer.update()
    if os.environ.get("REQ", "1") == "1": reqs += auto(sc)
    if reqs and os.environ.get("REQ", "1") == "1":
        import hd785_eng_req as HR
        HR.apply(_All(sc), reqs)
    drop(sc); nuts(sc)
    twins(sc)
    import flat_normals; flat_normals.run(list(sc.objects))          # плоские грани и острые рёбра для показа; форма не меняется
    for m in list(bpy.data.materials):                                    # одинаковые материалы разных файлов — один
        b = m.name.rsplit(".", 1)
        if len(b) == 2 and b[1].isdigit() and b[0] in bpy.data.materials: m.user_remap(bpy.data.materials[b[0]]); bpy.data.materials.remove(m)
    bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out)); print("ИТОГО", N, "деталей, заявок", len(reqs))


# лишние после сведения детали: в этих ушках стоят болты других рисунков (32 болта крышек по каталогу на 36 ушек, 4 заняты болтами рис. 14, 2 — рис. 7)
DROP = [("cover_bolt@01435-00855", (337.9, 595.0, 206.0)), ("cover_bolt@01435-00855", (405.5, 582.0, 234.0)),
        ("of_plug14@", (-609.0, 760.9, -621.0)), ("of_oring15@", (-609.0, 763.0, -621.0)), ("connector_plug@", (-50.7, 692.2, 542.4)), ("connector_plug@", (-41.3, 692.2, -438.4)),
        ("plug@6215-81-9520", (96.0, 192.0, 286.0)), ("plug@6215-81-9520", (163.0, 192.0, 286.0)), ("plug@6215-81-9520", (227.5, 192.0, 286.0)),          # на их местах датчики и ниппели рис. 25
        ("frontcover_bolt@01010-81275", (-709.5, 122.2, -481.6)),                     # в этом отверстии болт 38 щитка генератора (рис. 124)
        ("of_plug27@07040-12012", (365.0, 225.0, -378.0)), ("of_oring28@07002-22034", (368.0, 225.0, -378.0)),          # на его месте угольник 11 рис. 72
        ("o_ring@6215-81-9720", (96.0, 192.0, 291.5)), ("o_ring@6215-81-9720", (163.0, 192.0, 291.5)), ("o_ring@6215-81-9720", (227.5, 192.0, 291.5))]
RENAME = {"@A1510-004001": "@A1510-005001"}                               # выпускные коллекторы: исполнение заказчика — рис. 7


# болты, для которых модуль узла не подал заявку на отверстие (найдено сводкой 23.12.2026): болт, деталь, радиус отверстия (резьба — внутренний, проход — с зазором), мм
AUTO = [("intake_bracket_bolt@01010-81030", "6219-11-8610", 4.25), ("intake_plate_bolt@01010-81025", "intake_manifold@6219-11-4310", 4.25), ("intake_bolt@01011-81000", "intake_manifold@6219-11-4", 5.5),
        ("hi_bolt@01010-80850", "intake_manifold@6219-11-4", 3.4), ("hi_bolt@01010-80850", "air_heater@", 4.6), ("bolt@01010-61640@A6210", "cylinder_block", 7.0), ("bolt_fl@01435-00845@A4710", "ecu_case@", 3.4),
        ("adapter_bolt@01010-81030@A2041", "frontcover@", 4.25), ("pan_flange_bolt@01435-01020", "pan_gasket_upper@", 5.5), ("cf_bolt@01010-81080@A5210", "adapter_gasket@", 5.5), ("frontcover_bolt@01011-81230", "oilpump_case@", 6.8),
        ("bolt@01435-01016@A6210-001002", "connector_clip@08193-20010", 5.5), ("hm_bolt@01010-80820", "bc_heater@", 3.4), ("bolt_fl@01435-00845@A4710", "ecu_board@", 4.5)]


def auto(sc):
    """Заявки на отверстия по самим болтам: ось и длина стержня — по вершинам болта; только для болтов, которые пересекают деталь."""
    import numpy as np
    from mathutils.bvhtree import BVHTree
    W, T, out = {}, {}, []

    def w(o):
        if o.name not in W:
            v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", v); m = np.array(o.matrix_world); W[o.name] = v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        return W[o.name]

    def t(o):
        if o.name not in T: T[o.name] = BVHTree.FromPolygons(w(o).tolist(), [f.vertices[:] for f in o.data.polygons])
        return T[o.name]
    ob = list(sc.collection.all_objects)
    for bn, hn, r in AUTO:
        H = [o for o in ob if hn in o.name]; n = 0
        for b in [o for o in ob if o.name.startswith(bn)]:
            v = w(b); c = v.mean(0); ev, E = np.linalg.eigh(np.cov((v - c).T)); a = E[:, 2 if abs(ev[2] - ev[1]) > abs(ev[1] - ev[0]) else 0]; q = (v - c) @ a; rr = np.linalg.norm((v - c) - np.outer(q, a), axis=1); L = np.ptp(q)
            if rr[q < q.min() + .2 * L].max() > rr[q > q.max() - .2 * L].max(): a = -a; q = -q                      # a — от конца к головке
            k = v[q < q.min() + .5 * L]; k = (k.min(0) + k.max(0)) / 2; k = k - a * ((k - c) @ a); hd = q[rr > 1.3 * rr[q < q.min() + .3 * L].max()].min(); P = k + a * hd; D = hd - q.min()
            for h in H:
                hv = w(h)
                if (v.min(0) < hv.max(0)).all() and (v.max(0) > hv.min(0)).all() and t(b).overlap(t(h)):
                    f = lambda u: [round(float(u[0]), 3), round(float(u[2]), 3), round(float(-u[1]), 3)]; n += 1
                    st = next((x for x in np.arange(0.0, D, .0005) if ((P - a * x > hv.min(0) - .001) & (P - a * x < hv.max(0) + .001)).all()), 0.0)      # точка входа — в габарите детали, иначе заявка не находит её
                    out.append(dict(fig="AUTO", host=h.name, p=f((P - a * st) * 1e3), a=[float(-a[0]), float(-a[2]), float(a[1])], r=r, depth=float((D - st) * 1e3 + 1.5), note="отверстие по болту %s Ø стержня %.1f" % (b.name, 2e3 * rr[q < q.min() + .3 * L].max())))
        print("АВТО %-36s × %-32s %d" % (bn, hn, n))
    return out


# приварные гайки под болты, которым в листе 2…6 мм не хватает резьбы (bolt_support 23.12.2026; ОЦЕНКА: на рисунках гайка не видна, отдельной позиции нет): болт, лист, Ø резьбы
NUTS = [("es_bolt@01435-00630", "es_bracket@6219-71-5410", 6)]


def nuts(sc):
    """Гайка 0,8 d на обратной стороне листа: место — луч от конца болта к листу по кольцу вокруг стержня. Если на месте гайки уже есть деталь (гайка каталога), не ставит."""
    import bmesh, numpy as np, hd785_fastener as FST
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    ob = list(sc.collection.all_objects); vv = lambda o: np.array([(o.matrix_world @ x.co)[:] for x in o.data.vertices]); tr = lambda v, o: BVHTree.FromPolygons(v.tolist(), [f.vertices[:] for f in o.data.polygons]); n = 0
    for bn, hn, d in NUTS:
        for b in [o for o in ob if o.name.startswith(bn)]:
            v = vv(b); c = v.mean(0); ev, E = np.linalg.eigh(np.cov((v - c).T)); a = E[:, 2 if abs(ev[2] - ev[1]) > abs(ev[1] - ev[0]) else 0]; q = (v - c) @ a; rr = np.linalg.norm((v - c) - np.outer(q, a), axis=1); L = np.ptp(q)
            if rr[q < q.min() + .2 * L].max() > rr[q > q.max() - .2 * L].max(): a = -a; q = -q                      # a — от конца к головке
            k = v[q < q.min() + .5 * L]; k = (k.min(0) + k.max(0)) / 2; k = k - a * ((k - c) @ a) + a * q.min(); u = np.cross(a, [.3, .5, .8]); u /= np.linalg.norm(u); w = np.cross(a, u); best = None
            for h in [o for o in ob if hn in o.name]:
                t = tr(vv(h), h); hit = [t.ray_cast(Vector(k - a * .002 + (u * math.cos(f) + w * math.sin(f)) * d * .00068), Vector(a), L + .002) for f in np.arange(8) * math.pi / 4]; D = [x[3] - .002 for x in hit if x[0] is not None]
                if len(D) >= 6 and np.ptp(D) < 2e-4 and (best is None or min(D) < best[0]): best = (min(D), h)
            if best is None or best[0] < .3e-3 * d: continue                                                        # болт не у этого листа или резьбы хватает без гайки
            D, h = best; base = k + a * (D + 2e-5); bm = bmesh.new(); FST.nut(bm, Vector(base), Vector(-a), d / 1e3, .8e-3 * d); nv = np.array([x.co[:] for x in bm.verts]); tn = BVHTree.FromBMesh(bm); bad = []
            for o in ob:
                if o in (b, h) or o.type != "MESH": continue
                bb = np.array([(o.matrix_world @ Vector(x))[:] for x in o.bound_box])
                if (bb.min(0) < nv.max(0)).all() and (bb.max(0) > nv.min(0)).all() and tr(vv(o), o).overlap(tn): bad.append(o.name)
            if bad: bm.free(); print("без гайки: %s — на месте уже %s" % (b.name, bad)); continue                       # гайка каталога или следующий лист
            bm.transform(h.matrix_world.inverted()); bm.from_mesh(h.data); bm.to_mesh(h.data); bm.free(); h.data.update(); n += 1; print("ГАЙКА М%d %s → %s" % (d, b.name, h.name))
    print("ГАЕК приварено", n)


def drop(sc):
    import bpy
    from mathutils import Vector
    for tag, p in DROP:
        q = Vector((p[0] / 1e3, -p[2] / 1e3, p[1] / 1e3)); L = sorted((((o.matrix_world @ (sum((Vector(c) for c in o.bound_box), Vector()) / 8)) - q).length, o.name) for o in sc.collection.all_objects if o.name.startswith(tag))
        if L and L[0][0] < 0.02: bpy.data.objects.remove(bpy.data.objects[L[0][1]]); print("снят", L[0][1])
        else: print("НЕ НАЙДЕН", tag, p, L[:1])
    for o in sc.collection.all_objects:
        for a, b in RENAME.items():
            if a in o.name: o.name = o.name.replace(a, b)


class _All:
    """Все коллекции двигателя как одна (hd785_eng_req ждёт coll.objects)."""

    def __init__(self, sc): self.objects = sc.collection.all_objects


def swap(src, folder, out, names):
    """Заменить в готовом двигателе только узлы names: старые коллекции удаляются, новые файлы ставятся, отверстия режутся только в новых деталях."""
    import bpy
    import hd785_engine_pose as EP
    import hd785_eng_req as HR
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src)); sc = bpy.context.scene; Mi = EP.matrix().inverted(); n0 = len(sc.objects); new = []
    for n in names:
        c = bpy.data.collections.get(n)
        if c is None: c = bpy.data.collections.new(n); sc.collection.children.link(c)          # новый узел
        k0 = len(c.objects)
        for o in list(c.objects): bpy.data.objects.remove(o)
        with bpy.data.libraries.load("%s/%s.blend" % (folder, n)) as (a, d): d.objects = list(a.objects)
        obs = [o for o in d.objects if o is not None and o.type == "MESH"]
        for o in obs: c.objects.link(o)
        bpy.context.view_layer.update()
        if UNITS.get(n, (0, "e"))[1] == "m":
            for o in obs: o.matrix_world = Mi @ o.matrix_world
        new += obs; print("%-12s было %d, стало %d деталей" % (n, k0, len(obs)))
    bpy.context.view_layer.update(); reqs = []; nm = {o.name for o in new}
    for f in sorted(os.listdir(folder)):
        if f.endswith(".req.json") and f[:-9] in UNITS: reqs += [q for q in json.load(open(os.path.join(folder, f))) if any(x.startswith(q["host"]) for x in nm)]
    reqs += [q for q in auto(sc) if q["host"] in nm]
    if reqs: HR.apply(_All(sc), reqs)
    drop(sc); twins(sc)
    import flat_normals; flat_normals.run([o for o in sc.objects if o.name in nm])
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out)); print("ИТОГО", n0, "→", len(sc.objects), "деталей, заявок", len(reqs))


if __name__ == "__main__":
    if sys.argv[1] == "build": build(sys.argv[2], sys.argv[3:])
    elif sys.argv[1] == "swap": swap(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:])
    else: merge(sys.argv[2], sys.argv[3], sys.argv[4:])
