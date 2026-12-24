"""bn.py <case|rear> <шаг, мм> <выход.npz>"""
import bpy, sys, time; t = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True)
import numpy as np, hd785_sdf as SD, hd785_tx_case as C, hd785_tx_out as O
w, st, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]; f, b, h = (C.case_field, C.CASE_BOX, O.case_holes()) if w == "case" else (C.rear_field, C.REAR_BOX, O.rear_holes())
X, F = SD.cast_np(f, (np.array(b[0]) - 0.0371) / 1e3, np.array(b[1]) / 1e3, st / 1e3, log=w); print("%.0f с" % (time.time() - t), flush=True)
X, F, g = SD.cut_manifold(X, F, [(np.array(q[0]) / 1e3, q[1], q[2] / 1e3, q[3] / 1e3) for q in h], log=w); np.savez(out, X=X, F=F); import resource; print("%.0f с, память %.1f ГБ" % (time.time() - t, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6))
