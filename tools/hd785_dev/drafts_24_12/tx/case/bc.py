"""bc.py <case|rear> <шаг> <выход.blend> — отливка с отверстиями, контроль: оболочки, род, объём, открытые рёбра."""
import bpy, sys, time; t = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True)
import bmesh, numpy as np, hd785_tx_case as C, hd785_tx_out as O, hd785_eng_lib as L
w, st, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]; f, b, h, n = (C.case_field, C.CASE_BOX, O.case_holes(), "tx_case") if w == "case" else (C.rear_field, C.REAR_BOX, O.rear_holes(), "tx_rear_case")
bm = C.mesh(f, b[0], b[1], st); s = C.main_shell(bm); import hd785_sdf as SD; bm = SD.slim(bm, log=n); g = lambda: 1 - (len(bm.verts) - len(bm.edges) + len(bm.faces)) / 2
print("ОТЛИВКА", n, "оболочки", s[:4], "род", g(), "граней", len(bm.faces), "%.0f с" % (time.time() - t), flush=True); g0 = g(); v0 = L.vol(bm)
L.cut(bm, h, 28); print("ОТЛИВКА", n, "отверстий", len(h), "род", g0, "→", g(), "масса %.0f → %.0f кг" % (abs(v0) * 7.2e-6, abs(L.vol(bm)) * 7.2e-6), "открытых", L.open_edges(bm), "%.0f с" % (time.time() - t))
me = bpy.data.meshes.new(n); bm.to_mesh(me); o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o); bpy.ops.wm.save_as_mainfile(filepath=out)
