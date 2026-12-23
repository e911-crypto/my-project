"""Узлы двигателя SAA12V140E-3 отдельными файлами и сведение их в один двигатель (23.12.2026).

  python3 eng_units.py build <папка> [узел …]      — собрать узлы (каждый — свой процесс unit_build.py), файл <папка>/<узел>.blend
  python3 eng_units.py merge <папка> <eng.blend> [узел …]   — свести готовые узлы: коллекция на узел, оси двигателя, отверстия по заявкам (REQ узлов)
Узел правится и пересобирается один; полный двигатель сводится из готовых файлов, а не строится заново.
"""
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
    "damper": (["hd785_damper.build_damper", "hd785_damper.build_pulley"], "e"), "odamper": (["hd785_output_damper.build_damper"], "e"),
    "fsupport": (["hd785_frontsupport.build_front_support"], "e"), "intake": (["hd785_intake.build_intake"], "e"),
    "exh": (["hd785_exhaust.build_exhaust", "hd785_turbo.build_turbos", "hd785_turbo_oil.build_unit"], "e"), "tpipes": (["hd785_turbo_pipes.build"], "e"),
    "chargeair": (["hd785_chargeair.build_on_engine"], "e"), "oilpump": (["hd785_oilpump.build_pump"], "e"), "waterpump": (["hd785_waterpump.build_pump"], "e"),
    "thermostat": (["hd785_thermostat.build", "hd785_thermostat.build_rear"], "e"), "fandrive": (["hd785_fandrive.build"], "e"),
    "eng_water": (["hd785_eng_water.build"], "e"), "blockcov": (["hd785_eng_blockcov.build"], "e"),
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
    if reqs and os.environ.get("REQ", "1") == "1":
        import hd785_eng_req as HR
        HR.apply(_All(sc), reqs)
    drop(sc)
    for m in list(bpy.data.materials):                                    # одинаковые материалы разных файлов — один
        b = m.name.rsplit(".", 1)
        if len(b) == 2 and b[1].isdigit() and b[0] in bpy.data.materials: m.user_remap(bpy.data.materials[b[0]]); bpy.data.materials.remove(m)
    bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out)); print("ИТОГО", N, "деталей, заявок", len(reqs))


# лишние после сведения детали: в этих ушках стоят болты других рисунков (32 болта крышек по каталогу на 36 ушек, 4 заняты болтами рис. 14, 2 — рис. 7)
DROP = [("cover_bolt@01435-00855", (337.9, 595.0, 206.0)), ("cover_bolt@01435-00855", (405.5, 582.0, 234.0)),
        ("of_plug14@", (-609.0, 760.9, -621.0)), ("of_oring15@", (-609.0, 763.0, -621.0)), ("connector_plug@", (-50.7, 692.2, 542.4)), ("connector_plug@", (-41.3, 692.2, -438.4))]      # на их местах ниппели PM Clinic
RENAME = {"@A1510-004001": "@A1510-005001"}                               # выпускные коллекторы: исполнение заказчика — рис. 7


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


if __name__ == "__main__":
    if sys.argv[1] == "build": build(sys.argv[2], sys.argv[3:])
    else: merge(sys.argv[2], sys.argv[3], sys.argv[4:])
