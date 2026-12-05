"""Быстрая правка материала кожи в готовых файлах (то же, что теперь делает cloth.py)."""
import bpy, json, sys, numpy as np
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
EM = float(sys.argv[sys.argv.index("--") + 1]); H2 = json.load(open(S + "nw/head2.json")); E = H2["skinE"]; S0 = (238, 200, 182)
lb = lambda c: 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]; SK = [0.5 * s0 + 0.5 * min(255.0, v * lb(S0) / lb(E)) for s0, v in zip(S0, E)]
lin = lambda c: [((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c]
for f in ("nw/figure_new.blend", "nw/figure_168.blend"):
    bpy.ops.wm.open_mainfile(filepath=S + f); b = bpy.data.objects["mh_body"]; me = b.data
    me.materials[0].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*lin([c / 255 for c in SK]), 1)
    a = me.color_attributes["em"]; z = np.array([(b.matrix_world @ v.co).z for v in me.vertices]); k = b.matrix_world.to_scale()[2]
    for i, zz in enumerate(z / k):
        t = min(1.0, max(0.0, (zz - 1.50) / 0.09)); e = EM * t * t * (3 - 2 * t); a.data[i].color = (e, e, e, 1.0)
    bpy.ops.wm.save_as_mainfile(filepath=S + f); print("patched", f, "skin", np.round(SK), "scale", round(k, 4))
