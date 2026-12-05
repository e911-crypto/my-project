"""Телосложение морфами Reom поверх перенесённой формы: MORPHS='{"Chest_Breast Size":0.3,...}' python body_morph.py -- src dst"""
import bpy, sys, os, json, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]; M = json.loads(os.environ.get("MORPHS", "{}")); K = float(os.environ.get("KD", 0.9))
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices]); n = len(co); J = RL.joints(co)
sm = lambda x, a_, b_: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a_) / (b_ - a_), 0, 1)); nb = J["spine.003_tail"][2]; w = 1 - sm(co[:, 2], nb - 0.01, nb + 0.03)
for nm, k in M.items(): d = RL.delta(nm, n); co += d * k * K * w[:, None]; print("морф %s %+.2f: наибольший сдвиг %.1f мм" % (nm, k, np.linalg.norm(d, axis=1).max() * abs(k) * K * 1e3))
for v, c in zip(me.vertices, co): v.co = c
me.update(); bpy.ops.wm.save_as_mainfile(filepath=a[1])
