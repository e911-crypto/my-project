"""Лосины (и при желании топ) материалом по зонам тела позы: по координатам стоячей модели (атрибут rest_co).
Ткань гладкая, непрозрачная, матовая; в промежности — гладкая (правила проекта)."""
import bpy, numpy as np
def _fabric(name, rgb, rough=0.62, sheen=0.35):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
    for k in ("Sheen Weight", "Sheen"):
        if k in b.inputs: b.inputs[k].default_value = sheen; break
    if "Sheen Roughness" in b.inputs: b.inputs["Sheen Roughness"].default_value = 0.4
    return m
def apply(bo, legg=True, top=False, waist=1.005, ankle=0.17):
    me = bo.data; rc = np.zeros(len(me.vertices) * 3, np.float32); me.attributes["ny_rest"].data.foreach_get("vector", rc); rc = rc.reshape(-1, 3)
    part = np.zeros(len(me.vertices), np.int32); me.attributes["part"].data.foreach_get("value", part)
    slots = {}
    def slot(m):
        if m.name not in slots:
            me.materials.append(m); slots[m.name] = len(me.materials) - 1
        return slots[m.name]
    if legg: iL = slot(_fabric("leggings_blue", (0.30, 0.55, 0.80)))
    if top: iT = slot(_fabric("top_violet", (0.33, 0.18, 0.55)))
    n = 0
    for p in me.polygons:
        vs = list(p.vertices); c = rc[vs].mean(0); pa = np.bincount(part[vs], minlength=5).argmax()
        if legg and ankle < c[2] < waist and pa not in (1, 2): p.material_index = iL; n += 1
        elif top and 1.13 < c[2] < 1.36 and pa == 0: p.material_index = iT; n += 1
    print("одежда: граней %d" % n)
