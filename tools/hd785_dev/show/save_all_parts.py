"""Записать в репозиторий части сцены по списку групп (22.12.2026): python3 save_all_parts.py <show.blend> [номер_части …]
Состав частей — PARTS; шасси делится на 18 / 19 пополам по алфавиту, баки — часть 28. Без номеров — все части, кроме двигателя (он собирается
build_engine.py). После записи обновить снимок: scene_manifest.py <show.blend> assets_src/hd785_scene/show_manifest.json."""
import os
import sys

import bpy

PARTS = {"17_body": ["body"], "18_chassis": 0, "19_chassis": 1, "20_front_brakes_L": ["front_brakes_L"], "21_front_brakes_R": ["front_brakes_R"],
         "22_power_shafts": ["power_shafts"], "23_power_tx": ["power_tx"], "24_wheel_front": ["wheel_front"], "25_wheel_inner": ["wheel_inner"],
         "26_wheel_outer": ["wheel_outer"], "27_wheels": ["wheels"], "28_tanks": 2, "29_front_support": ["front_support"], "30_deck": ["deck"],
         "31_greasepump": ["greasepump"], "32_pto_pump_sh": ["pto_pump_sh"], "33_pto_pump_bc": ["pto_pump_bc"], "34_pto_pump_tc": ["pto_pump_tc"],
         "36_hyd_suction": ["hyd_suction"], "37_hyd_demand": ["hyd_demand"], "38_exhaust": ["exhaust", "body_exhaust"], "39_cooling": ["cooling"],
         "40_cab": ["cab"], "41_access": ["cab_step", "stairway", "deck_rails", "guards", "exterior", "rear_panel"], "42_cowl": ["cowl"], "43_cab_int": ["cab_int"],
         "44_engine": ["blk"]}                              # двигатель в осях машины (22.12.2026): модули в переделке (шаг цилиндров 199), сборка с нуля даст другое
i = next(k for k, a in enumerate(sys.argv) if a.endswith(".blend"))
src, want = sys.argv[i], sys.argv[i + 1:]
bpy.ops.wm.open_mainfile(filepath=src)
outdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets_src", "hd785_scene")
tank = lambda o: o.name.startswith(("fueltank", "hydtank"))
CH = sorted([o for o in bpy.data.collections["chassis"].objects if o.type == "MESH"], key=lambda o: o.name)
L = [o for o in CH if not tank(o)]; h = len(L) // 2
for part, cols in PARTS.items():
    if want and part.split("_")[0] not in want:
        continue
    if isinstance(cols, int):
        objs = (L[:h], L[h:], [o for o in CH if tank(o)])[cols]
        for o in objs: o["coll"] = "chassis"; o["hide"] = bool(o.hide_render)
    else:
        objs = []
        for c in cols:
            for o in bpy.data.collections[c].objects:
                o["coll"] = c; o["hide"] = bool(o.hide_render); objs.append(o)
    p = os.path.join(outdir, "part_%s.blend" % part); bpy.data.libraries.write(p, set(objs), compress=True)
    mb = os.path.getsize(p) / 1e6; print("PART", part, len(objs), "деталей  %.1f МБ" % mb, flush=True)
    assert mb < 1900, "часть больше 1,9 ГБ — Git LFS не примет, разделить"
