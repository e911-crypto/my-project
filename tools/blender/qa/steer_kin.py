"""Кинематика рулевой трапеции HD785-7: группы деталей и поза по углу левого кулака (рад; + — левое колесо внутреннее). Точки — из модулей hd785_susp_front, hd785_steer_front.
22.12.2026: рама v3 и лист 9JY03190 — рычаг 0,594 м, пальцы цилиндров и рычага вертикальные, шкворень с продольным наклоном."""
import bpy, math, sys
from mathutils import Vector, Matrix
sys.path.insert(0, '/home/user/my-project/tools/blender')
import hd785_susp_front as HSF, hd785_steer_front as HST, hd785_steer_cyl as HSC; import hd785_front_brakes as HFB
Bv = lambda p: Vector((p[0], -p[2], p[1]))          # Godot -> Blender
G = lambda v: Vector((v.x, v.z, -v.y))              # Blender -> Godot
def ctr(o): return sum((o.matrix_world @ Vector(v) for v in o.bound_box), Vector()) / 8
SIDES = ('L', 'R')
SX = {s: HSF.SIDE[s]['sx'] for s in SIDES}
J = {s: HSF.joints(s) for s in SIDES}
D = Vector((0.0, 0.0, HST.Z_D))                     # ось пальца D — вертикаль через (0, z_D)
KP = {s: Vector(HST.kp_axis(SX[s])).normalized() for s in SIDES}
A = {s: Vector(J[s]['A']) for s in SIDES}
TIE = {s: Vector(J[s]['TIE']) for s in SIDES}
CYL = {s: Vector(J[s]['CYL']) for s in SIDES}
CI = {s: Vector((SX[s] * HST.X_TIE_IN, HST.Y_LINK, HST.Z_TIE_IN)) for s in SIDES}
P1 = {s: Vector((SX[s] * HST.CYL_PIN[0], HST.CYL_Y, HST.CYL_PIN[1])) for s in SIDES}
LT = {s: (TIE[s] - CI[s]).length for s in SIDES}
L0 = {s: (CYL[s] - P1[s]).length for s in SIDES}
def rot_axis(p0, axis, ang):
    """матрица Blender: поворот на ang вокруг оси (Godot-точка p0, Godot-направление axis)"""
    pb, ab = Bv(p0), Bv(axis).normalized()
    return Matrix.Translation(pb) @ Matrix.Rotation(ang, 4, ab) @ Matrix.Translation(-pb)
def rot_g(p, p0, axis, ang):
    return G(rot_axis(p0, axis, ang) @ Bv(p))
def lever_pt(s, phi): return rot_g(CI[s], D, Vector((0, 1, 0)), phi)
def solve(f, a, b, n=60):
    fa = f(a)
    for _ in range(n):
        m = (a + b) / 2; fm = f(m)
        if (fm > 0) == (fa > 0): a, fa = m, fm
        else: b = m
    return (a + b) / 2
def pose_angles(thL):
    """thL — угол левого кулака (рад, вокруг kp_axis). → phi рычага, thR."""
    tL = rot_g(TIE['L'], A['L'], KP['L'], thL)
    phi = solve(lambda p: (lever_pt('L', p) - tL).length - LT['L'], -1.2, 1.2) if abs(thL) > 1e-9 else 0.0
    # корень рядом с нулём: сканируем
    if abs(thL) > 1e-9:
        best = None
        for k in range(-120, 121):
            p = k * 0.01; v = (lever_pt('L', p) - tL).length - LT['L']
            if best is None or abs(v) < abs(best[1]): best = (p, v)
        lo, hi = best[0] - 0.01, best[0] + 0.01
        phi = solve(lambda p: (lever_pt('L', p) - tL).length - LT['L'], lo, hi)
    cR = lever_pt('R', phi)
    best = None
    for k in range(-120, 121):
        t = k * 0.01; v = (rot_g(TIE['R'], A['R'], KP['R'], t) - cR).length - LT['R']
        if best is None or abs(v) < abs(best[1]): best = (t, v)
    thR = solve(lambda t: (rot_g(TIE['R'], A['R'], KP['R'], t) - cR).length - LT['R'], best[0] - 0.01, best[0] + 0.01)
    return phi, thR
# ---------------- группы
KNUCKLE_PN = ('561-40-81311', '561-40-81170', '01011-63620', '01643-33690', '561-40-81510', '561-40-81150', '01010-61650',
              '01643-31645', '07000-B2105', '561-40-61531', '561-40-61330', '561-40-61631', '01010-81425', '569-40-61710')
PIPE_FIGS = {'L': ('F4400-029024', 'F4400-029025A', 'F4400-029026'), 'R': ('F4400-029011', 'F4400-029012A', 'F4400-029013')}
BRAKE_FIGS = {'L': ('F4400-029014', 'F4400-029015', 'F4400-029016', 'F4400-029017'), 'R': ('F4400-029001', 'F4400-029002', 'F4400-029003', 'F4400-029004')}      # тормоз и ступица — и вне своих коллекций
def groups():
    """KN — всё, что поворачивается со шкворнем (корпус стойки, рычаг, тормоз, ступица, колесо, трубки); LEV — рычаг трапеции; TIE, BAR, ROD — тяги, гильзы, штоки; остальное неподвижно."""
    g = {k: [] for k in ('KN_L', 'KN_R', 'LEV', 'TIE_L', 'TIE_R', 'BAR_L', 'BAR_R', 'ROD_L', 'ROD_R')}
    for o in bpy.data.objects:
        if o.type != 'MESH' or not len(o.data.vertices): continue
        n = o.name; q = n.split('@'); pn = q[1] if len(q) > 1 else ''; c = G(ctr(o)); s = 'L' if c.x > 0 else 'R'; sf = HSF.SIDE[s]
        cols = [cc.name for cc in o.users_collection]
        if 'front_brakes_' + s in cols or any('@' + k in n for k in PIPE_FIGS[s] + BRAKE_FIGS[s]):
            if q[0] not in ('шланг', 'спираль защитная'): g['KN_' + s].append(o)
            continue
        if 'wheels' in cols:
            if abs(abs(c.x) - 4.325 / 2) < 0.6 and abs(c.z - 2.85) < 0.9: g['KN_' + s].append(o)
            continue
        if any('@' + sf[k] in n for k in ('cyl', 'valve', 'lube')):
            if pn not in HSF.ROD_PN: g['KN_' + s].append(o)                       # шток с кожухом и датчиком стоят на пальце рамы
            continue
        if '@' + sf['lever'] in n:
            if pn in KNUCKLE_PN: g['KN_' + s].append(o)
            continue
        if '@' + HSC.FIGS[s]['fig'] in n:
            rod = q[0] in ('piston_rod', 'piston', 'piston_nut', 'piston_ring', 'wear_ring') or (c - CYL[s]).length < 0.09
            g[('ROD_' if rod else 'BAR_') + s].append(o); continue
        if '@J3630-009001' in n:
            dxz = lambda P: math.hypot(c.x - P.x, c.z - P.z)
            if q[0] == 'tyaga' or dxz(TIE[s]) < 0.09: g['TIE_' + s].append(o)
            elif q[0] in ('eye', 'snapring', 'oring') or (q[0] == 'bushing' and pn == '07137-05008'): g['TIE_' + s].append(o)
            else: g['LEV'].append(o)
    return g
def cyl_frame(s, p2):
    return HSC.cyl_axes(P1[s], p2)[0]
def tie_frame(s, a, b):
    return HSC.cyl_axes(a, b)[0]
class Rig:
    def __init__(self):
        self.g = groups(); self.base = {o.name: o.matrix_world.copy() for k in self.g for o in self.g[k]}
        self.F0 = {s: cyl_frame(s, CYL[s]) for s in SIDES}
        self.T0 = {s: tie_frame(s, CI[s], TIE[s]) for s in SIDES}
    def moves(self, thL):
        """Матрицы (Blender) групп для угла thL и поза: {'KN_L': M, …}, dict(phi, thR, ext_L, ext_R, tie_err)."""
        phi, thR = pose_angles(thL); th = {'L': thL, 'R': thR}; out = {'phi': phi, 'thR': thR}; mv = {'LEV': rot_axis(D, Vector((0, 1, 0)), phi)}
        for s in SIDES:
            mv['KN_' + s] = rot_axis(A[s], KP[s], th[s]); p2 = rot_g(CYL[s], A[s], KP[s], th[s]); L = (p2 - P1[s]).length
            mv['BAR_' + s] = cyl_frame(s, p2) @ self.F0[s].inverted(); mv['ROD_' + s] = Matrix.Translation(Bv((p2 - P1[s]).normalized() * (L - L0[s]))) @ mv['BAR_' + s]
            ci, te = lever_pt(s, phi), rot_g(TIE[s], A[s], KP[s], th[s]); mv['TIE_' + s] = tie_frame(s, ci, te) @ self.T0[s].inverted()
            out['ext_' + s] = L - L0[s]; out['tie_err_' + s] = (te - ci).length - LT[s]
        return mv, out
    def set(self, thL):
        mv, out = self.moves(thL)
        for k, m in mv.items():
            for o in self.g[k]: o.matrix_world = m @ self.base[o.name]
        return out
