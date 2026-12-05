"""Поза: сидит нога на ногу в офисном кресле. python pose_sit.py -- src_168.blend dst.blend
Скелетная деформация по группам вершин (бедро, голень, стопа, плечо, предплечье, кисть); обувь, ногти — вместе с костями; кресло строится под фигуру."""
import bpy, bmesh, json, math, sys, os, numpy as np
from mathutils import Vector
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"
a = sys.argv[sys.argv.index("--") + 1:]; src, dst = a[0], a[1]
J = {k: np.array(v, float) for k, v in json.load(open(S + "nw/J.json")).items()}
NI = json.load(open(S + "nw/nails.json"))
bpy.ops.wm.open_mainfile(filepath=S + src)
root = bpy.data.objects["Figure"]; k = root.scale[0]
body = bpy.data.objects["mh_body"]; me = body.data; N = len(me.vertices)
def sm(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def nrm(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def rot_between(u, v):
    u = nrm(u); v = nrm(v); c = float(u @ v); ax = np.cross(u, v); s_ = np.linalg.norm(ax)
    if s_ < 1e-9: return np.eye(3)
    ax /= s_; K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + s_ * K + (1 - c) * K @ K
def rot_axis(ax, ang):
    ax = nrm(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K
class X:                                             # p -> R p + t
    def __init__(s, R=np.eye(3), t=np.zeros(3)): s.R = R; s.t = t
    def __call__(s, P): return P @ s.R.T + s.t
    def pt(s, p): return s.R @ p + s.t
    @staticmethod
    def about(c, R): return X(R, c - R @ c)
    def then(s, o): return X(o.R @ s.R, o.R @ s.t + o.t)      # сначала self, потом o
W = {g.name: np.zeros(N) for g in body.vertex_groups}; gn = {g.index: g.name for g in body.vertex_groups}
for v in me.vertices:
    for g in v.groups: W[gn[g.group]][v.index] = g.weight
BONES = [n for n in W if not n.startswith("soft_") and n not in ("eyes", "jaw")]
tot = np.maximum(sum(W[n] for n in BONES), 1e-6)
FING = ["index", "middle", "ring", "pinky", "thumb"]
TR = {}
P0 = np.array([d.co[:] for d in me.shape_keys.key_blocks[0].data]) if me.shape_keys else np.array([v.co[:] for v in me.vertices])
# ---------------- ноги
hipL, kneeL, ankL = J["l-upper-leg"], J["l-knee"], J["l-ankle"]; hipR, kneeR, ankR = J["r-upper-leg"], J["r-knee"], J["r-ankle"]
Lth = np.linalg.norm(kneeL - hipL)
def leg(sd, hip, knee, ank, dT, dS, dF, twist=0.0):
    R1 = rot_between(knee - hip, dT); T1 = X.about(hip, R1)
    k2 = T1.pt(knee); R2 = rot_between(R1 @ (ank - knee), dS)
    if twist: R2 = rot_axis(dS, twist) @ R2
    T2 = T1.then(X.about(k2, R2)); a2 = T2.pt(ank)
    f0 = J[sd + "-foot-2"] - ank; R3 = rot_between(T2.R @ f0, dF); T3 = T2.then(X.about(a2, R3))
    return T1, T2, T3, k2, a2
dTL = nrm([0.10, -1.0, -0.03]); T1L, T2L, T3L, KL, AL = leg("l", hipL, kneeL, ankL, dTL, nrm([0.02, -0.10, -1.0]), nrm([0.16, -1.0, -0.04]))
# правая нога сверху: колено — над левым коленом/нижней частью бедра
KR_t = KL + np.array([-0.045, 0.060, float(os.environ.get("SIT_KZ", 0.150))])
T1R, T2R, T3R, KR, AR = leg("r", hipR, kneeR, ankR, KR_t - hipR, nrm([0.30, -0.42, -0.86]), nrm([0.22, -0.72, -0.66]), twist=math.radians(float(os.environ.get("SIT_TW", 12))))
print("knees L", KL.round(3), "R", KR.round(3), "ankles L", AL.round(3), "R", AR.round(3))
for sd, T1, T2, T3 in (("L", T1L, T2L, T3L), ("R", T1R, T2R, T3R)):
    TR["thigh." + sd] = T1; TR["shin." + sd] = T2; TR["foot." + sd] = T3; TR["toe." + sd] = T3
# ---------------- руки: кисти лежат на верхнем (правом) колене
def arm(sd, dU, target, pron_up):
    SD_ = "L" if sd == "l" else "R"; wu, wf_, wh = W["upperarm." + SD_] / tot, W["forearm." + SD_] / tot, W["hand." + SD_] / tot      # суставы — по самой сетке (руки опущены, данные скелета от исходной позы)
    wt_ = np.clip(1 - wu - wf_ - wh - sum(W["%s%d.%s" % (f_, i_, SD_)] for f_ in FING for i_ in (1, 2, 3)) / tot, 0, 1)
    cen = lambda w_: (P0 * w_[:, None]).sum(0) / w_.sum()
    sh = cen(wu * wt_); el = cen(wu * wf_); wr = cen(wf_ * wh); kn = cen(sum(W["%s1.%s" % (f_, SD_)] for f_ in FING[:4]) / tot)
    sh = sh + 0.25 * (sh - el) * 0 + np.array([0, 0, 0.0])
    R1 = rot_between(el - sh, dU); T1 = X.about(sh, R1); e2 = T1.pt(el)
    dFo = nrm(target - e2); R2 = rot_between(R1 @ (wr - el), dFo)
    d0 = np.array(NI["L" if sd == "l" else "R"]["d"]); d1 = R2 @ R1 @ d0                 # тыльная сторона кисти после поворота
    up = nrm(pron_up); pa = d1 - (d1 @ dFo) * dFo; pb = up - (up @ dFo) * dFo
    ang = math.atan2(float(np.cross(pa, pb) @ dFo), float(pa @ pb)); TWM = math.radians(float(os.environ.get("SIT_PRON", 95))); ang = max(-TWM, min(TWM, ang))
    R2 = rot_axis(dFo, ang) @ R2                                                         # ладонью вниз (в пределах естественной пронации)
    T2 = T1.then(X.about(e2, R2)); w2 = T2.pt(wr)
    h0 = kn - wr; R3 = rot_between(T2.R @ h0, nrm(dFo + np.array([0, 0, -0.22]))); T3 = T2.then(X.about(w2, R3))
    print("arm", sd, "rest shoulder", sh.round(3), "elbow", el.round(3), "wrist", wr.round(3), "-> elbow", e2.round(3), "wrist", w2.round(3), "pronation deg %.0f" % math.degrees(ang))
    return T1, T2, T3
HZ = float(os.environ.get("SIT_HZ", 0.085))
T1a, T2a, T3a = arm("l", nrm([0.20, -0.30, -0.93]), KR + np.array([0.060, 0.035, HZ]), [0.25, 0.0, 1.0])
T1b, T2b, T3b = arm("r", nrm([-0.22, -0.26, -0.94]), KR + np.array([-0.055, 0.115, HZ + 0.005]), [-0.25, 0.0, 1.0])
for sd, T1, T2, T3 in (("L", T1a, T2a, T3a), ("R", T1b, T2b, T3b)):
    TR["upperarm." + sd] = T1; TR["forearm." + sd] = T2; TR["hand." + sd] = T3
    for f_ in FING:
        for i_ in (1, 2, 3): TR["%s%d.%s" % (f_, i_, sd)] = T3
GL = float(os.environ.get("SIT_GL", 0.30))
def skin(P):
    out = P.copy()
    for n, T in TR.items():
        if n in W: out += (W[n] / tot)[:, None] * (T(P) - P)
    for sd, T in (("L", T1L), ("R", T1R)):                                               # ягодицы частично идут за бедром
        if "soft_glute." + sd in W: out += (GL * W["soft_glute." + sd] * (1 - sum(W[n] for n in TR if n in W) / tot).clip(0, 1))[:, None] * (T(P) - P)
    return out
if me.shape_keys:
    for kb in me.shape_keys.key_blocks:
        P = np.array([d.co[:] for d in kb.data]); Q = skin(P)
        for d, q in zip(kb.data, Q): d.co = q
else:
    P = np.array([v.co[:] for v in me.vertices]); Q = skin(P)
    for v, q in zip(me.vertices, Q): v.co = q
me.update()
# ---------------- обувь и ногти
sh = bpy.data.objects["shoes"]; P = np.array([v.co[:] for v in sh.data.vertices]); Q = P.copy()
for sd, T2, T3 in ((1, T2L, T3L), (-1, T2R, T3R)):
    m = P[:, 0] * sd > 0; wf = (1 - sm((P[m, 2] - (ankL[2] + 0.015)) / 0.06))[:, None]; Q[m] = wf * T3(P[m]) + (1 - wf) * T2(P[m])
for v, q in zip(sh.data.vertices, Q): v.co = q
nl = bpy.data.objects["nails"]; P = np.array([v.co[:] for v in nl.data.vertices]); Q = P.copy()
for sd, T3 in ((1, T3a), (-1, T3b)):
    m = P[:, 0] * sd > 0; Q[m] = T3(P[m])
for v, q in zip(nl.data.vertices, Q): v.co = q
# ---------------- посадка на пол: подошва левого ботинка на z=0
lz = float(Q.min()); SQ = np.array([v.co[:] for v in sh.data.vertices]); zmin = float(SQ[SQ[:, 0] > 0][:, 2].min())
root.location.z = -zmin * k; bpy.context.view_layer.update()
_PB = np.array([d.co[:] for d in me.shape_keys.key_blocks[0].data]) if me.shape_keys else np.array([v.co[:] for v in me.vertices])
BW = _PB * k + np.array(root.location)                                                   # мир, после посадки
thL = W["thigh.L"] / tot > 0.5; pel = (W["pelvis"] / tot > 0.4) if "pelvis" in W else thL
seat_z = float(np.percentile(BW[thL][:, 2], 2)) + 0.012
y_back = float(BW[(BW[:, 2] > seat_z + 0.12) & (BW[:, 2] < seat_z + 0.50) & (np.abs(BW[:, 0]) < 0.15)][:, 1].max())
y_butt = float(BW[(BW[:, 2] > seat_z - 0.02) & (BW[:, 2] < seat_z + 0.12)][:, 1].max()); kneeY = float(KL[1] * k)
print("seat z %.3f, back y %.3f, butt y %.3f, knee y %.3f, eye level %.3f" % (seat_z, y_back, y_butt, kneeY, 1.74 * k + root.location.z))
# ---------------- офисное кресло
def mat(name, rgb, rough, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; return m
M_FAB = mat("chair_fabric", (0.035, 0.04, 0.05), 0.92); M_PL = mat("chair_plastic", (0.012, 0.012, 0.014), 0.45); M_CR = mat("chair_chrome", (0.75, 0.76, 0.78), 0.18, 1.0)
parts = []
def box(name, c, size, m, bev=0.02, rx=0.0, rz=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=c); o = bpy.context.active_object; o.name = name; o.scale = size; o.rotation_euler = (rx, 0, rz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bev > 0:
        bv = o.modifiers.new("bev", "BEVEL"); bv.width = bev; bv.segments = 4; bpy.ops.object.modifier_apply(modifier="bev")
    o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    parts.append(o); return o
def cyl(name, c, r, h, m, rx=0.0, ry=0.0, rz=0.0, verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=c, rotation=(rx, ry, rz)); o = bpy.context.active_object; o.name = name
    o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = len(p.vertices) == 4
    parts.append(o); return o
y_f = kneeY + 0.085; y_b = y_butt + 0.035; cy = (y_f + y_b) / 2; SD = y_b - y_f; SW = 0.50; ST = 0.085
box("chair_seat", (0, cy, seat_z - ST / 2), (SW, SD, ST), M_FAB, 0.032)
box("chair_seat_shell", (0, cy, seat_z - ST - 0.012), (SW - 0.05, SD - 0.05, 0.03), M_PL, 0.012)
BT = math.radians(9); BH = 0.56; bz = seat_z + 0.13 + BH / 2; by = y_back + 0.045 + 0.02
box("chair_back", (0, by + math.sin(BT) * 0.10, bz), (0.46, 0.075, BH), M_FAB, 0.03, rx=-BT)
box("chair_back_shell", (0, by + math.sin(BT) * 0.10 + 0.042, bz), (0.42, 0.02, BH - 0.06), M_PL, 0.008, rx=-BT)
box("chair_spine", (0, by + 0.065, seat_z + 0.07), (0.07, 0.03, 0.34), M_PL, 0.01, rx=-BT * 0.6)
box("chair_spine2", (0, (cy + by + 0.065) / 2 + 0.03, seat_z - ST - 0.03), (0.07, abs(by + 0.065 - cy) + 0.08, 0.028), M_PL, 0.01)
for sg in (1, -1):
    ax_ = sg * (SW / 2 + 0.035)
    box("chair_arm_post", (ax_, cy + 0.03, seat_z + 0.055), (0.028, 0.05, 0.27), M_PL, 0.008)
    box("chair_arm_link", (sg * (SW / 2 - 0.02), cy + 0.03, seat_z - ST - 0.02), (0.14, 0.05, 0.026), M_PL, 0.008)
    box("chair_arm_pad", (ax_, cy + 0.005, seat_z + 0.20), (0.075, 0.27, 0.032), M_PL, 0.013)
zb0 = seat_z - ST - 0.027
cyl("chair_mech", (0, cy, zb0 - 0.02), 0.07, 0.04, M_PL)
cyl("chair_lift", (0, cy, (zb0 + 0.10) / 2), 0.025, zb0 - 0.10, M_CR)
cyl("chair_lift_cover", (0, cy, 0.10 + 0.11), 0.036, 0.20, M_PL)
cyl("chair_hub", (0, cy, 0.105), 0.05, 0.06, M_PL)
for i in range(5):
    an = math.radians(90 + 72 * i); dx, dy = math.cos(an), math.sin(an); L = 0.30
    box("chair_leg", (dx * L / 2, cy + dy * L / 2, 0.092), (L, 0.05, 0.03), M_PL, 0.011, rz=an)
    cyl("chair_caster_stem", (dx * L, cy + dy * L, 0.070), 0.012, 0.03, M_PL, verts=16)
    cyl("chair_caster", (dx * L, cy + dy * L, 0.030), 0.030, 0.045, M_PL, ry=math.pi / 2, rz=an + math.pi / 2)
bpy.ops.object.select_all(action='DESELECT')
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); ch = bpy.context.active_object; ch.name = "chair"
bpy.ops.wm.save_as_mainfile(filepath=S + dst); print("saved", dst, "chair parts", len(parts))
