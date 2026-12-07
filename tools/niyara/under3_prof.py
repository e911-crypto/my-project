import bpy, sys, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
bpy.ops.wm.open_mainfile(filepath=S + "reom/V23pose.blend"); o = bpy.data.objects["cm_reom"]; me = o.data; n = len(me.vertices); co = np.array([v.co[:] for v in me.vertices]); W = RL.weights()
w = np.zeros(n); tot = np.zeros(n)
for nm, (idx, ww) in W.items():
    if nm.startswith("DEF-"):
        tot[idx] += ww
        if any(k in nm for k in ("upper_arm", "forearm", "hand", "palm", "f_", "thumb")): w[idx] += ww
at = me.attributes.new("u3_wa", 'FLOAT', 'POINT'); at.data.foreach_set("value", (w / np.maximum(tot, 1e-9)).astype(np.float32))
o.modifiers["sub"].levels = 3; dg = bpy.context.evaluated_depsgraph_get(); em = o.evaluated_get(dg).to_mesh(); nv = len(em.vertices)
V = np.empty(nv * 3, np.float32); em.vertices.foreach_get("co", V); V = V.reshape(-1, 3).astype(float); wa = np.empty(nv, np.float32); em.attributes["u3_wa"].data.foreach_get("value", wa)
xs = np.arange(0.06, 0.235, 0.01)
for zz in (1.34, 1.36, 1.38, 1.40, 1.42, 1.44, 1.46, 1.48, 1.50):
    s = (np.abs(V[:, 2] - zz) < 0.004) & (V[:, 0] > 0); P = V[s]; wq = wa[s]; rb, rf = [], []
    for x0 in xs:
        q = np.abs(P[:, 0] - x0) < 0.005
        if q.sum(): kb = np.argmax(P[q][:, 1]); kf = np.argmin(P[q][:, 1]); rb.append("%3.0f/%.1f" % (P[q][kb, 1] * 1e3, wq[q][kb])); rf.append("%4.0f/%.1f" % (P[q][kf, 1] * 1e3, wq[q][kf]))
        else: rb.append("  -   "); rf.append("  -   ")
    print("z=%.2f сзади  y(мм)/w_arm по x=60..230: " % zz + " ".join(rb)); print("       спереди                         : " + " ".join(rf))
