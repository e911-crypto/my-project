"""Нормали для показа: острые рёбра (> 40°) получают метку, большие плоские грани остаются плоскими (вес по площади грани).
Без этого гладкая заливка тянет скругления по плоским граням — деталь на кадре выглядит мятой (23.12.2026, крышки экрана 6219-11-9230,
лапы передней опоры, картер маховика, поддон). Форма сетки не меняется. Плотные сетки (> LIM рёбер) и крепёж не трогаются."""
import re

import bpy
import numpy as np

LIM = 60000
SKIP = re.compile(r"bolt|washer|nut|screw|ring|spring|hose|tube|wire|cable|harness|seal|label|plate_text|logo")


def mark(m):
    """Метки острых рёбер по углу между гранями; прежние метки сохраняются. Возвращает, сколько добавлено."""
    ne, nl, nf = len(m.edges), len(m.loops), len(m.polygons)
    le = np.empty(nl, int); m.loops.foreach_get("edge_index", le); fn = np.empty(nf * 3); m.polygons.foreach_get("normal", fn); fn = fn.reshape(-1, 3)
    lt = np.empty(nf, int); m.polygons.foreach_get("loop_total", lt); lf = np.repeat(np.arange(nf), lt)
    od = np.argsort(le, kind="stable"); s, f = le[od], lf[od]; two = np.nonzero(s[1:] == s[:-1])[0]; hit = (fn[f[two]] * fn[f[two + 1]]).sum(1) < np.cos(np.radians(40))
    a = m.attributes.get("sharp_edge") or m.attributes.new("sharp_edge", "BOOLEAN", "EDGE"); sh = np.zeros(ne, bool); a.data.foreach_get("value", sh); n = int(sh.sum()); sh[s[two[hit]]] = True; a.data.foreach_set("value", sh)
    return int(sh.sum()) - n


def run(objs):
    by, k, add = {}, 0, 0
    for o in objs:
        if o.type == "MESH" and 12 < len(o.data.edges) < LIM and not SKIP.search(o.name.split("@")[0]) and not o.modifiers: by.setdefault(o.data.name, []).append(o)
    for L in by.values():
        m = L[0].data
        if all(not p.use_smooth for p in m.polygons): continue
        add += mark(m); w = L[0].modifiers.new("w", "WEIGHTED_NORMAL"); w.mode = "FACE_AREA"; w.weight = 100; w.keep_sharp = True
        L[0]["_w"] = 1; k += 1
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    for L in by.values():
        o = L[0]
        if "_w" not in o: continue
        m = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); o.modifiers.clear(); del o["_w"]
        for q in L: q.data = m
    print("НОРМАЛИ: сеток", k, "меток острых рёбер добавлено", add)
