"""Нияра за рулём HD785-7 (кабина по каталогу, hd785_cab_fit). Поза — по геометрии кабины и замерам тела, касания — числом.
python pose.py -- params.json out.blend
Шаги: кабина (сдвиг кресла, вылет руля, нажатая педаль газа) -> скелет (таз, позвоночник, голова, ключицы, руки на ободе
по хвату «9 и 3», ноги: правая на газе, левая на полу) -> подбор положения таза по подушке и спинке (по сетке тела)
-> пальцы до касания обода (по сетке кисти) -> запекание -> прижатие мягких тканей к сиденью, одежда следом -> проверки."""
import bpy, bmesh, sys, os, json, math, time
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
sys.path.insert(0, '/tmp/claude-0/s/980377828174/scratchpad/ny')
from nyk import *

T0 = time.time()
ARGS = sys.argv[sys.argv.index('--') + 1:]
PRM = json.load(open(ARGS[0])); OUT = ARGS[1]
REP = {}
def log(*a):
    print('[%6.1f]' % (time.time() - T0), *a, flush=True)

def g2b(p): return np.array([p[0], -p[2], p[1]], float)
def b2g(p): return np.array([p[0], p[2], -p[1]], float)

bpy.ops.wm.open_mainfile(filepath=S + '/ny/ny_rig.blend', load_ui=False)
sc = bpy.context.scene
with bpy.data.libraries.load(S + '/ny/cab/cab.blend', link=False) as (src, dst):
    dst.collections = ['chassis']
cab = dst.collections[0]; sc.collection.children.link(cab)
CAB = [o for o in cab.all_objects if o.type == 'MESH' and len(o.data.vertices)]
log('кабина: объектов', len(CAB))

def gbb(o):
    M = np.array(o.matrix_world); V = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', V)
    V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; return V.min(0), V.max(0)

def move_obj(o, fn):
    """fn: Godot-координаты (N,3) -> новые Godot-координаты; применяется к вершинам в мире, матрица объекта -> единичная."""
    M = np.array(o.matrix_world); V = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', V)
    V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    G = np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1); G = fn(G)
    V = np.stack([G[:, 0], -G[:, 2], G[:, 1]], 1)
    o.matrix_world = Matrix.Identity(4); o.data.vertices.foreach_set('co', V.ravel()); o.data.update()

# ---------------- кабина: регулировки (ОЦЕНКА: ходов в источниках нет — см. отчёт) ----------------
SL = PRM['seat_slide']; TEL = PRM['wheel_tel']; PD = math.radians(PRM['pedal_deg'])
U_G = nrm([0.0, 0.79, 0.62]); NW_G = np.array([0.0, U_G[2], -U_G[1]])
HUB_G = np.array([2.21, 3.99, 3.68]) + NW_G * TEL
moved = {'seat': 0, 'wheel': 0, 'pedal': 0}
for o in CAB:
    lo, hi = gbb(o); glo = np.array([lo[0], lo[2], -hi[1]]); ghi = np.array([hi[0], hi[2], -lo[1]])
    nm = o.name
    seat = ('296039A' in nm and 'AS201327' not in nm) or ('296040' in nm) or \
           (glo[0] > 1.95 and ghi[0] < 2.50 and glo[1] > 3.30 and ghi[1] < 4.40 and glo[2] > 2.70 and ghi[2] < 3.56 and '@' in nm and '296039A' not in nm and 'K0200-2960' in nm and glo[1] > 3.30 and ghi[2] < 3.545)
    if seat and SL:
        move_obj(o, lambda G: G + np.array([0, 0, SL])); moved['seat'] += 1; continue
    if TEL and any(k in nm for k in ('56B-40-13110', '56B-40-13150', '561-06-8670301', '561-06-8670302', '56B-06-16711', '56B-06-16730', '561-40-85371')) or (TEL and nm == 'body_horn_hub'):
        if ghi[2] < 4.05 and glo[1] > 3.70:
            move_obj(o, lambda G: G + NW_G * TEL); moved['wheel'] += 1; continue
    if PD and ('702-16-73960' in nm or nm == 'body_pedal'):
        piv = np.array([0, 3.344, 3.945]); c, s = math.cos(PD), math.sin(PD)
        def rot(G, piv=piv, c=c, s=s, keep=(nm == 'body_pedal')):
            out = G.copy(); Q = G - piv; m = np.ones(len(G), bool)
            if keep: m = G[:, 1] > 3.336          # у корпуса педали поворачивается только подложка накладки
            out[m, 1] = piv[1] + Q[m, 1] * c - Q[m, 2] * s; out[m, 2] = piv[2] + Q[m, 1] * s + Q[m, 2] * c
            return out
        move_obj(o, rot); moved['pedal'] += 1
BD = math.radians(PRM.get('back_deg', 0.0))
if BD:
    piv = np.array([0, 3.52, 3.04 + SL]); c, s = math.cos(BD), math.sin(BD)
    for o in CAB:
        if any(k in o.name for k in ('AS182908', 'AS157143', 'AS163938', 'AS197031')):
            def rotb(G, piv=piv, c=c, s=s):
                out = G.copy(); Q = G - piv
                out[:, 1] = piv[1] + Q[:, 1] * c - Q[:, 2] * s; out[:, 2] = piv[2] + Q[:, 1] * s + Q[:, 2] * c
                return out
            move_obj(o, rotb); moved['back'] = moved.get('back', 0) + 1
log('регулировки: сдвиг кресла %.3f м, вылет руля %.3f м, газ %.1f°' % (SL, TEL, PRM['pedal_deg']), moved)
REP['cab_adjust'] = {'back_upright_deg': PRM.get('back_deg', 0.0), 'seat_slide_m': SL, 'wheel_tel_m': TEL, 'pedal_deg': PRM['pedal_deg'], 'moved': moved}

def obj(key):
    r = [o for o in CAB if key in o.name]; assert len(r) == 1, (key, [o.name for o in r]); return r[0]
CUSH, BACK, HREST = obj('AS157146'), obj('AS182908'), obj('AS197031')
WHEEL = obj('56B-40-13110')

def bvh_of(objs):
    V, F, off = [], [], 0
    for o in objs:
        M = np.array(o.matrix_world); co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; V.append(co)
        o.data.calc_loop_triangles(); t = np.empty(len(o.data.loop_triangles) * 3, int); o.data.loop_triangles.foreach_get('vertices', t)
        F.append(t.reshape(-1, 3) + off); off += len(co)
    V = np.vstack(V); F = np.vstack(F)
    return BVHTree.FromPolygons(V.tolist(), F.tolist(), epsilon=0.0), V, F

def sdist(bvh, P):
    out = np.full(len(P), 9.0); nr = np.zeros((len(P), 3))
    for i, p in enumerate(P):
        loc, n, idx, d = bvh.find_nearest(Vector(p), 0.25)
        if loc is None: continue
        v = np.array(p) - np.array(loc); s = float(v @ np.array(n)); out[i] = d if s >= 0 else -d; nr[i] = n
    return out, nr

# сиденье как замкнутые тела: наружная поверхность чехла (тот же сборщик s_pillow, что в hd785_cab_fit; чехол там — оболочка 2 мм)
sys.path.insert(0, '/home/user/my-project/tools/blender')
import hd785_cab_fit as CF
def solid_bvh(bms):
    V, F, off = [], [], 0
    for bm in bms:
        bm.verts.ensure_lookup_table(); G = np.array([v.co[:] for v in bm.verts])
        G = G + np.array([0, 0, SL])                                   # сдвиг кресла
        V.append(G); tri = bm.calc_loop_triangles()
        F.append(np.array([[l.vert.index for l in t] for t in tri]) + off); off += len(G)
    return np.vstack(V), np.vstack(F)
def back_rot(G):
    if not BD: return G
    piv = np.array([0, 3.52, 3.04 + SL]); c, s = math.cos(BD), math.sin(BD); out = G.copy(); Q = G - piv
    out[:, 1] = piv[1] + Q[:, 1] * c - Q[:, 2] * s; out[:, 2] = piv[2] + Q[:, 1] * s + Q[:, 2] * c; return out
_e1, _up, _fw = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
_cb = Vector((CF.OX, 3.4965, sum(CF.SEAT_Z) / 2))
cush_bm = CF.s_pillow(_cb, _e1, _up, _fw, 0.234, 0.245, 0.105, 0.036, CF._bolster(0.234, 0.245, side=0.032, front=0.014, dip=0.008))
_cbk = CF.BACK_Q + CF.BACK_W * 0.39 - CF.BACK_N * 0.1155
back_bm = CF.s_pillow(_cbk, _e1, CF.BACK_N, CF.BACK_W, 0.228, 0.29, 0.112, 0.036, CF._bolster(0.228, 0.29, side=0.040, front=0.0, dip=0.004, lumbar=0.014))
_chr = CF.BACK_Q + CF.BACK_W * 0.775 - CF.BACK_N * 0.10
head_bm = CF.s_pillow(_chr, _e1, CF.BACK_N, CF.BACK_W, 0.14, 0.085, 0.09, 0.03, CF._bolster(0.14, 0.085, 0.008, 0, 0))
def to_bvh(G, F):
    Bv = np.stack([G[:, 0], -G[:, 2], G[:, 1]], 1); return BVHTree.FromPolygons(Bv.tolist(), F.tolist(), epsilon=0.0), Bv
Gc, Fc = solid_bvh([cush_bm]); B_CUSH, CUSH_V = to_bvh(Gc, Fc)
Gb, Fb = solid_bvh([back_bm, head_bm]); B_BACK, BACK_V = to_bvh(back_rot(Gb), Fb)
# сверка с чехлом в сцене: габариты
for nm_, Vv, o_ in (('подушка', CUSH_V, CUSH), ('спинка', BACK_V, BACK)):
    lo_, hi_ = gbb(o_); log('замкнутое тело %s: %s..%s, чехол в сцене %s..%s' % (nm_, Vv.min(0).round(3), Vv.max(0).round(3), lo_.round(3), hi_.round(3)))

# ---------------- скелет ----------------
SK = Skel(); MS = json.load(open(S + '/ny/meas.json'))
ny = bpy.data.objects['ny']; body = bpy.data.objects['head']
import eyefix; log('глаза: проекции текстур — в системе головы', eyefix.fix_eye_materials(ny))
HUB = g2b(HUB_G); NWB = g2b(NW_G); UB = g2b(U_G); E1 = np.array([1.0, 0, 0])
WR, TR = 0.205, 0.0165

def Rx(d): return rot_axis([1, 0, 0], math.radians(d))

def grip_target(side):
    """Хват «9 и 3»: ладонь снаружи обода, пальцы обхватывают обод спереди, большой палец — со стороны водителя."""
    m = MS[side]; d0, p0, r0 = np.array(m['d0']), np.array(m['p0']), np.array(m['r0'])
    a = math.radians(PRM['grip_a']); a = a if side == 'L' else math.pi - a
    er = math.cos(a) * E1 + math.sin(a) * UB
    C = HUB + WR * er
    up = -math.sin(a) * E1 + math.cos(a) * UB
    if side == 'R': up = -up
    g, f = math.radians(PRM['gamma']), math.radians(PRM['phi'])
    p_t = -(er * math.cos(g) + NWB * math.sin(g))
    t_h = r0 * math.cos(f) + d0 * math.sin(f)
    Q = align2(p0, t_h, p_t, up)
    prof = {round(r[0], 2): r[1] for r in m['prof']}
    gd = PRM['grip_d']; ks = sorted(prof); skin = np.interp(gd, ks, [prof[k] for k in ks])
    h0 = SK.h0('DEF-hand.' + side)
    G0 = h0 + d0 * gd + p0 * (skin + TR + PRM['palm_gap'])
    W = C - Q @ (G0 - h0)
    return Q, W, C, er, up

def spec_factory(H, legs, arms):
    tp, t1, t2, t3 = PRM['pelvis'], PRM['sp1'], PRM['sp2'], PRM['sp3']
    kap = PRM['head_pitch'] - (tp + t1 + t2 + t3)
    m0 = (SK.h0('DEF-thigh.L') + SK.h0('DEF-thigh.R')) / 2
    SK.root_head = H - Rx(tp) @ (m0 - SK.h0('DEF-spine'))

    def spec(n, sk):
        if n == 'DEF-spine': return Rx(tp) @ sk.R0(n)
        if n == 'DEF-spine.001': return Rx(t1) @ sk.inherit(n)
        if n == 'DEF-spine.002': return Rx(t2) @ sk.inherit(n)
        if n == 'DEF-spine.003': return Rx(t3) @ sk.inherit(n)
        if n == 'DEF-spine.004': return Rx(0.45 * kap) @ sk.inherit(n)
        if n == 'DEF-spine.005': return Rx(0.35 * kap) @ sk.inherit(n)
        if n == 'DEF-spine.006': return Rx(PRM['head_pitch']) @ sk.R0(n)
        for s, sg in (('L', 1), ('R', -1)):
            if n == 'DEF-shoulder.' + s:
                return rot_axis([0, 0, 1], -sg * math.radians(PRM['clav'])) @ rot_axis([0, 1, 0], sg * math.radians(PRM['clav_up'])) @ sk.inherit(n)
            if arms and n in arms.get(s, {}): return arms[s][n](sk)
            if legs and n in legs.get(s, {}): return legs[s][n](sk)
        return None
    return spec

def arm_solver(side, fing):
    """Возвращает словарь: кость -> функция(skel) мирового поворота; локоть — IK по двум звеньям."""
    sg = 1 if side == 'L' else -1
    Q, W, C, er, up = grip_target(side)
    nU, nU1, nF, nF1, nH = ['DEF-%s.%s' % (b, side) for b in ('upper_arm', 'upper_arm', 'forearm', 'forearm', 'hand')]
    nU1 = 'DEF-upper_arm.%s.001' % side; nF1 = 'DEF-forearm.%s.001' % side
    Sr, Er, Wr = SK.h0(nU), SK.h0(nF), SK.h0(nH)
    L1, L2 = np.linalg.norm(Er - Sr), np.linalg.norm(Wr - Er)
    st = {}

    def f_upper(sk):
        Sw = sk.H[nU]
        pole = Sw + np.array([sg * PRM['elbow_out'], PRM['elbow_back'], -1.0])
        E = two_bone(Sw, W, L1, L2, pole)
        a, b = nrm(E - Sw), nrm(W - E); h = nrm(np.cross(a, b))
        Qu = align2(Er - Sr, SK.R0(nU)[:, 0], a, h)
        Qf = align2(Wr - Er, SK.R0(nF)[:, 0], b, h)
        D = Q @ Qf.T; tau = twist_angle(D, b)
        st.update(E=E, a=a, b=b, h=h, Qu=Qu, Qf=Qf, tau=tau, reach=np.linalg.norm(W - Sw) / (L1 + L2))
        return Qu @ SK.R0(nU)
    def f_upper1(sk): return st['Qu'] @ SK.R0(nU1)
    def f_fore(sk): return rot_axis(st['b'], PRM['tw_f'] * st['tau']) @ st['Qf'] @ SK.R0(nF)
    def f_fore1(sk): return rot_axis(st['b'], PRM['tw_f1'] * st['tau']) @ st['Qf'] @ SK.R0(nF1)
    def f_hand(sk): return Q @ SK.R0(nH)
    out = {nU: f_upper, nU1: f_upper1, nF: f_fore, nF1: f_fore1, nH: f_hand}
    for n, th in fing.items():                    # пальцы: сгиб вокруг локальной x (мировой поворот от унаследованного)
        def f(sk, n=n, th=th):
            R = sk.inherit(n); ax = R[:, 0]
            if isinstance(th, (list, tuple)):       # большой палец: (сгиб, отведение вокруг локальной z)
                R = rot_axis(R[:, 2], math.radians(th[1])) @ R; ax = R[:, 0]; th = th[0]
            return rot_axis(ax, math.radians(th)) @ R
        out[n] = f
    return out, st, (Q, W, C, er, up)

# ---------------- стопы ----------------
BOOT = {}
for s in ('L', 'R'):
    pts = []
    for o in bpy.data.objects:
        if o.name.startswith('g_boot') and o.name.endswith('_' + s):
            M = np.array(o.matrix_world); co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co)
            pts.append(co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
    BOOT[s] = np.vstack(pts)
FOOT_UP = np.array([0, 0, 1.0])
# сапог правой ноги (треугольники, покой) и детали кабины у педалей — для проверки пересечений при постановке стопы на газ
_bv, _bf, _off = [], [], 0
for o in bpy.data.objects:
    if o.name.startswith('g_boot') and o.name.endswith('_R') and o.type == 'MESH':
        M = np.array(o.matrix_world); co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co)
        o.data.calc_loop_triangles(); t = np.empty(len(o.data.loop_triangles) * 3, int); o.data.loop_triangles.foreach_get('vertices', t)
        _bv.append(co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]); _bf.append(t.reshape(-1, 3) + _off); _off += len(co) // 3
BOOT_TRI_V, BOOT_TRI_F = np.vstack(_bv), np.vstack(_bf)
FOOT_CAB = []
for o in CAB:
    lo, hi = gbb(o); glo = np.array([lo[0], lo[2], -hi[1]]); ghi = np.array([hi[0], hi[2], -lo[1]])
    if ghi[0] > 1.6 and glo[0] < 2.3 and ghi[1] > 3.2 and glo[1] < 3.9 and ghi[2] > 3.4 and glo[2] < 4.3: FOOT_CAB.append(o)
def _bvh_ids(objs):
    V, F, I, off = [], [], [], 0
    for j, o in enumerate(objs):
        M = np.array(o.matrix_world); co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co)
        V.append(co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]); o.data.calc_loop_triangles()
        t = np.empty(len(o.data.loop_triangles) * 3, int); o.data.loop_triangles.foreach_get('vertices', t)
        F.append(t.reshape(-1, 3) + off); I.append(np.full(len(t) // 3, j)); off += len(co) // 3
    return BVHTree.FromPolygons(np.vstack(V).tolist(), np.vstack(F).tolist(), epsilon=0.0), np.concatenate(I)
FOOT_CAB_BVH, FOOT_CAB_ID = _bvh_ids(FOOT_CAB)
log('детали кабины у педалей: %d, треугольников сапога %d' % (len(FOOT_CAB), len(BOOT_TRI_F)))

def pad_plane():
    """Плоскость рёбер накладки газа (после нажатия): точка низа, направление вверх по накладке, нормаль к водителю."""
    a = np.array([0, 3.344, 3.945]); b = np.array([0, 3.475, 4.035])
    c, s = math.cos(PD), math.sin(PD); q = b - a; b = a + np.array([0, q[1] * c - q[2] * s, q[1] * s + q[2] * c])
    dn = nrm(b - a); n = np.array([0, dn[2], -dn[1]])
    a = a + n * 0.015; b = b + n * 0.015          # верх рёбер
    a[0] = b[0] = 1.993
    return g2b(a), g2b(b), g2b(dn), g2b(n)

_FT = {}
def foot_target(side):
    if side not in _FT: _FT[side] = _foot_target(side)
    return _FT[side]

def _foot_target(side):
    sg = 1 if side == 'L' else -1
    Bt = BOOT[side]; sole_z = Bt[:, 2].min(); xc = (Bt[:, 0].min() + Bt[:, 0].max()) / 2
    fwd0, dn0 = np.array([0, -1.0, 0]), np.array([0, 0, -1.0])
    if side == 'R' and PRM.get('rfoot_on_pedal', True):
        A, Bp, dn, n = pad_plane()
        # точка подушки стопы (ОЦЕНКА: 72 % длины от пятки) — на плоскость накладки; положение вдоль — пока пятка над полом
        ball0 = np.array([xc + PRM['rfoot_dx'], 0.1215 - 0.72 * 0.289, sole_z])
        SOLE = Bt[Bt[:, 2] < sole_z + 0.015][::3]; FLZ = g2b([0, 3.2705, 0])[2]
        def place(yaw_deg, xoff):
            fwd = rot_axis(n, -sg * math.radians(yaw_deg)) @ dn
            Q = align2(dn0, fwd0, -n, fwd)
            for t in np.linspace(0.0, 1.0, 201):
                P = A + (Bp - A) * t + n * PRM['gap']; P[0] = 1.993 + xoff
                floor = ((SOLE - ball0) @ Q.T + P)[:, 2].min() - FLZ
                if floor >= 0.0005: return Q, P, t, floor
            return None
        yaw0, x0 = PRM['rfoot_yaw'], PRM['rfoot_x']; cand = [(yaw0, x0)]
        if PRM.get('rfoot_search', False):
            # перебор: разворот носка и сдвиг по накладке; подушка стопы — на накладке (x 1,958..2,028, запас 10 мм)
            Y = np.arange(-10, 40.1, 2.5); X = np.arange(-0.025, 0.0251, 0.005)
            cand = sorted([(y_, x_) for y_ in Y for x_ in X], key=lambda c_: abs(c_[0] - yaw0) / 10 + abs(c_[1] - x0) / 0.02)
        chosen = None; tried = []
        for y_, x_ in cand:
            pl = place(y_, x_)
            if pl is None: continue
            Q, P, t, floor = pl
            if PRM.get('rfoot_search', False):
                Vb = (BOOT_TRI_V - ball0) @ Q.T + P
                bb = BVHTree.FromPolygons(Vb.tolist(), BOOT_TRI_F.tolist(), epsilon=0.0); ov = bb.overlap(FOOT_CAB_BVH)
                hit = sorted({FOOT_CAB[FOOT_CAB_ID[j]].name for _, j in ov})
                tried.append((y_, round(x_, 3), len(ov), hit[:3]))
                if ov: continue
            chosen = (y_, x_, Q, P, t, floor); break
        if PRM.get('rfoot_search', False) and chosen is None:
            tb = sorted(tried, key=lambda r: r[2])[:12]
            for r in tb: log('   стопа: разворот %.1f° сдвиг %+.3f пересечений %d %s' % r)
            hits = {}
            for r in tried:
                for h_ in r[3]: hits[h_] = hits.get(h_, 0) + 1
            log('   мешают (в скольких вариантах):', sorted(hits.items(), key=lambda kv: -kv[1])[:10])
            raise SystemExit('нет положения правой стопы без пересечений')
        if PRM.get('rfoot_search', False):
            log('правая стопа: перебор %d положений; исходное (%.1f°, %+.3f) — пересечений %s; выбрано: разворот носка %.1f°, сдвиг %+.3f м' % (len(tried), yaw0, x0, tried[0][2:] if tried else None, chosen[0], chosen[1]))
            REP['rfoot_search'] = {'tried': len(tried), 'initial': tried[0] if tried else None, 'chosen_yaw_deg': chosen[0], 'chosen_x': chosen[1]}
        y_, x_, Q, P, t, floor = chosen
        ank = P + Q @ (SK.h0('DEF-foot.R') - ball0)
        return Q, ank, {'pad_t': t, 'heel_above_floor_m': floor, 'yaw_deg': y_, 'x_off': x_}
    # левая — на полу (резиновый коврик кабины не моделирован: пол FL = 3,27)
    yaw = math.radians(PRM['lfoot_yaw'])
    fwd = rot_axis([0, 0, 1], sg * yaw) @ fwd0
    Q = align2(dn0, fwd0, dn0, fwd)
    heel0 = np.array([xc, 0.1215, sole_z])
    P = g2b([PRM['lfoot_x'], 3.27 + PRM['gap'], PRM['lfoot_heel_z']])
    ank = P + Q @ (SK.h0('DEF-foot.L') - heel0)
    return Q, ank, {}

def leg_solver(side):
    sg = 1 if side == 'L' else -1
    Q, A, info = foot_target(side)
    nT, nT1, nS, nS1, nFt = 'DEF-thigh.%s' % side, 'DEF-thigh.%s.001' % side, 'DEF-shin.%s' % side, 'DEF-shin.%s.001' % side, 'DEF-foot.%s' % side
    Tr, Kr, Ar = SK.h0(nT), SK.h0(nS), SK.h0(nFt)
    L1, L2 = np.linalg.norm(Kr - Tr), np.linalg.norm(Ar - Kr)
    st = dict(info)

    def f_thigh(sk):
        Hh = sk.H[nT]
        fwd = Q @ np.array([0, -1.0, 0])
        pole = A + fwd * 0.4 + np.array([sg * PRM['knee_out'], 0, 0.6])
        K = two_bone(Hh, A, L1, L2, pole)
        a, b = nrm(K - Hh), nrm(A - K); h = nrm(np.cross(a, b))
        Qt = align2(Kr - Tr, SK.R0(nT)[:, 0], a, h); Qs = align2(Ar - Kr, SK.R0(nS)[:, 0], b, h)
        D = Q @ Qs.T; tau = twist_angle(D, b)
        st.update(K=K, a=a, b=b, Qt=Qt, Qs=Qs, tau=tau, reach=np.linalg.norm(A - Hh) / (L1 + L2))
        return Qt @ SK.R0(nT)
    def f_thigh1(sk): return st['Qt'] @ SK.R0(nT1)
    def f_shin(sk): return rot_axis(st['b'], 0.3 * st['tau']) @ st['Qs'] @ SK.R0(nS)
    def f_shin1(sk): return rot_axis(st['b'], 0.7 * st['tau']) @ st['Qs'] @ SK.R0(nS1)
    def f_foot(sk): return Q @ SK.R0(nFt)
    return {nT: f_thigh, nT1: f_thigh1, nS: f_shin, nS1: f_shin1, nFt: f_foot}, st, (Q, A)

FING = {}
for s in ('L', 'R'):
    FING[s] = {}
    for f in ('index', 'middle', 'ring', 'pinky'):
        for k, v in zip(('01', '02', '03'), PRM['curl'][f]): FING[s]['DEF-f_%s.%s.%s' % (f, k, s)] = v
    t = PRM['thumb']; FING[s]['DEF-thumb.01.%s' % s] = (t[0], t[1]); FING[s]['DEF-thumb.02.%s' % s] = t[2]; FING[s]['DEF-thumb.03.%s' % s] = t[3]
if 'curl_side' in PRM:
    for s, d in PRM['curl_side'].items():
        for n, v in d.items(): FING[s][n] = v

def build(H):
    arms, ast, legs, lst = {}, {}, {}, {}
    for s in ('L', 'R'):
        arms[s], ast[s], _ = arm_solver(s, FING[s]); legs[s], lst[s], _ = leg_solver(s)
    SK.solve(spec_factory(H, legs, arms))
    return ast, lst

def apply_pose():
    B = SK.basis()
    for n, (q, loc) in B.items():
        pb = ny.pose.bones[n]; pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Quaternion(q.tolist()); pb.location = Vector(loc.tolist())
    bpy.context.view_layer.update()

# временно без деформации одежды (ускорение подбора)
GAR = [o for o in bpy.data.objects if o.name.startswith('g_')]
for o in GAR:
    for md in o.modifiers:
        if md.type == 'ARMATURE': md.show_viewport = False

def body_co(o=None):
    o = o or body; dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); oe.to_mesh_clear()
    M = np.array(o.matrix_world); return co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]

# покой: области тела по весам
NB = len(body.data.vertices); names = [g.name for g in body.vertex_groups]; gi = {n: i for i, n in enumerate(names)}
WB = np.zeros((NB, len(names)))
for v in body.data.vertices:
    for g in v.groups: WB[v.index, g.group] = g.weight
DOM = WB.argmax(1); REST = np.empty(NB * 3); body.data.vertices.foreach_get('co', REST); REST = REST.reshape(-1, 3)
def region(*pref): return np.isin(DOM, [gi[n] for n in names if n.startswith(pref)])

# ---------------- сапоги: верх (голенище, язык, шнуровка, задник) гнётся вместе с кожей под ним, подошва и рант — жёстко со стопой ----
# В риге все части сапога на 100 % DEF-foot: при посадке голень отклоняется от стопы (левая −22°, правая +16°), а голенище
# остаётся прямым — открывается лодыжка (замечание заказчика по кадру сбоку, 15.12.2026). Веса верха — от 8 ближайших вершин
# кожи этой ноги (обратные расстояния), переход от жёсткой стопы к весам кожи — по высоте над подошвой (BOOT_Z0..BOOT_Z1).
from mathutils.kdtree import KDTree
def boot_reweight():
    Mb = np.array(body.matrix_world); RW = REST @ Mb[:3, :3].T + Mb[:3, 3]; z0, z1 = PRM.get('boot_z', [0.0, 0.045]); out = {}
    for s in 'LR':
        cand = np.nonzero(np.isin(DOM, [gi[n] for n in names if n.startswith(('DEF-shin', 'DEF-foot', 'DEF-toe')) and (n.endswith('.' + s) or ('.' + s + '.') in n)]))[0]
        kd = KDTree(len(cand))
        for i, j in enumerate(cand): kd.insert(RW[j], i)
        kd.balance(); foot = gi['DEF-foot.' + s]; n_re = 0
        for o in GAR:
            if not (o.name.startswith('g_boot') and o.name.endswith('_' + s)) or o.name.startswith(('g_boot_sole', 'g_boot_welt')): continue
            M = np.array(o.matrix_world); co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co)
            P = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
            u = np.clip((P[:, 2] - z0) / (z1 - z0), 0, 1); t = u * u * (3 - 2 * u)
            W = np.zeros((len(P), len(names)))
            for i, p in enumerate(P):
                nn = kd.find_n(p, 8); idx = [cand[r[1]] for r in nn]; dw = 1.0 / (np.array([r[2] for r in nn]) + 1e-4)
                W[i] = (WB[idx] * dw[:, None]).sum(0) / dw.sum()
            W = W / np.maximum(W.sum(1, keepdims=True), 1e-9) * t[:, None]; W[:, foot] += 1 - t
            for vg in list(o.vertex_groups): o.vertex_groups.remove(vg)
            used = np.nonzero(W.max(0) > 0.002)[0]
            for g in used:
                vg = o.vertex_groups.new(name=names[g]); col = W[:, g]
                for i in np.nonzero(col > 0.002)[0]: vg.add([int(i)], float(col[i]), 'REPLACE')
            n_re += len(P)
        out[s] = n_re
    return out
if PRM.get('boot_fix', False):
    log('сапоги: верх перевешан по коже голени, вершин', boot_reweight())
SEATV = region('DEF-spine', 'DEF-pelvis', 'DEF-thigh') & (REST[:, 2] < 1.0) & (REST[:, 2] > 0.45)
SEAT_HI = SEATV & (REST[:, 2] > PRM.get('seat_zmin', 0.80)) & (np.abs(REST[:, 0]) < 0.10)   # седалищная зона      # ягодицы и верх бедра: по ним — посадка; ниже — прижатие
BACKV = region('DEF-spine', 'DEF-pelvis', 'DEF-shoulder', 'DEF-breast') & (REST[:, 1] > 0.0) & (REST[:, 2] > 0.75) & (REST[:, 2] < 1.48)

# толщина одежды над кожей (покой): брюки на ягодицах, куртка на спине
def gar_gap(gname, mask):
    o = bpy.data.objects[gname]; bv, _, _ = bvh_of([o]); P = REST[mask][::7]
    d = np.array([bv.find_nearest(Vector(p), 0.05)[3] or 0.05 for p in P]); return float(np.median(d))
T_TR = gar_gap('g_trouser_main', SEATV & (REST[:, 1] > 0.03) & (REST[:, 2] > 0.75))
T_JK = gar_gap('g_jacket_navy', BACKV & (REST[:, 2] > 1.05) & (REST[:, 2] < 1.25))
log('одежда над кожей: брюки на ягодицах %.1f мм, куртка на спине %.1f мм' % (T_TR * 1e3, T_JK * 1e3))
REP['cloth_gap_mm'] = {'trousers_seat': T_TR * 1e3, 'jacket_back': T_JK * 1e3}

# ---------------- подбор таза: подушка (просадка мягких тканей) и спинка ----------------
H = g2b([2.21, PRM['hip_y0'], 3.04 + SL + PRM['hip_z0']])
for it in range(PRM.get('iters', 4)):
    ast, lst = build(H); apply_pose(); V = body_co()
    Ps = V[SEAT_HI]; ds, _ = sdist(B_CUSH, Ps)
    Pb = V[BACKV]; db, _ = sdist(B_BACK, Pb)
    tgt_s = PRM['skin_gap'] - PRM['sink']; tgt_b = PRM['skin_gap'] - PRM['back_sink']
    zb_ = REST[BACKV][:, 2]; xb_ = np.abs(REST[BACKV][:, 0]); low = (zb_ < 1.10) & (xb_ < 0.08); scap = (zb_ >= 1.20) & (zb_ < 1.42) & (xb_ < 0.09)
    ms, mb, msc = ds.min(), db[low].min(), db[scap].min()
    dz = tgt_s - ms; dyb = tgt_b - mb                # спинка: сдвиг назад (+y) уменьшает зазор
    dth = 0.0
    if PRM.get('fit_thorax', True):                  # грудной отдел — к спинке (лопатки касаются)
        dth = -math.degrees(math.atan2(msc - (PRM['skin_gap'] - PRM['scap_sink']), 0.38)) * 0.9
        PRM['sp1'] += dth / 3; PRM['sp2'] += dth / 3; PRM['sp3'] += dth / 3
    log('итер %d: таз %s  подушка min %.1f мм (цель %.1f)  поясница min %.1f (цель %.1f)  лопатки %.1f (цель %.1f)  sp3 %.1f°' % (it, b2g(H).round(4), ms * 1e3, tgt_s * 1e3, mb * 1e3, tgt_b * 1e3, msc * 1e3, (PRM['skin_gap'] - PRM['scap_sink']) * 1e3, PRM['sp1'] + PRM['sp2'] + PRM['sp3']))
    H = H + np.array([0, -dyb * 1.0, dz * 1.0])
    if abs(dz) < 0.0007 and abs(dyb) < 0.0007 and abs(dth) < 0.3: break
def wrist(s):
    nH = 'DEF-hand.' + s; nF1 = 'DEF-forearm.%s.001' % s
    rel = (SK.Rw[nF1] @ SK.R0(nF1).T).T @ (SK.Rw[nH] @ SK.R0(nH).T)
    d0 = np.array(MS[s]['d0']); p0 = np.array(MS[s]['p0']); r0 = np.array(MS[s]['r0']); dd = rel @ d0
    return math.degrees(math.atan2(dd @ p0, dd @ d0)), math.degrees(math.atan2(dd @ r0, dd @ d0))
if PRM.get('tune_grip', True):
    best = None
    for g_ in PRM['tune_gamma']:
        for f_ in PRM['tune_phi']:
            for eo in PRM['tune_eout']:
                for eb in PRM['tune_eback']:
                    PRM.update(gamma=g_, phi=f_, elbow_out=eo, elbow_back=eb)
                    ast_, _ = build(H)
                    J = 0.0; info = []
                    for s in ('L', 'R'):
                        fl, dv = wrist(s); ext = -fl; uln = -dv; tau = abs(math.degrees(ast_[s]['tau'])); el = 180 - ang(ast_[s]['a'], ast_[s]['b'])
                        J += max(0, ext - 15) ** 2 + max(0, -ext) ** 2 + max(0, uln - 12) ** 2 + max(0, -uln) ** 2 + 0.05 * max(0, tau - 45) ** 2 + 0.02 * max(0, el - 135) ** 2 + 0.02 * max(0, 95 - el) ** 2
                        info.append((round(ext, 1), round(uln, 1), round(tau, 1), round(el, 1)))
                    J += 0.002 * (g_ - 20) ** 2
                    if best is None or J < best[0]: best = (J, g_, f_, eo, eb, info)
    PRM.update(gamma=best[1], phi=best[2], elbow_out=best[3], elbow_back=best[4])
    log('хват подобран: gamma %.0f°, phi %.0f°, локоть наружу %.2f, назад %.2f  (разгиб, локт. откл., закрутка, локоть) L/R %s  J %.2f' % (best[1], best[2], best[3], best[4], best[5], best[0]))
    REP['grip'] = {'gamma': best[1], 'phi': best[2], 'elbow_out': best[3], 'elbow_back': best[4]}

# ---------------- взгляд: через лобовое стекло на дорогу впереди ----------------
# Глазные яблоки eyeA (правый глаз, −x) и eyeB (левый, +x) — сферы R 16,8 мм на кости головы; радужка — текстура в системе
# объекта: проекция на плоскость (e1, e2), центр радужки (a0, b0) мм — из узлов материала ny_rig.blend (замер eyemat.py).
EYEP = {'eyeA': ((0.99378, 0.11067, 0.01275), (0.0, -0.11445, 0.99343), -0.4448, 1.2173),
        'eyeB': ((0.99988, 0.0157, 0.00149), (0.0, -0.09428, 0.99555), -0.3468, 1.0111)}
R_EYE = 0.0168
def pupil_local(k):
    e1, e2, a0, b0 = EYEP[k]; e1, e2 = np.array(e1), np.array(e2); g = nrm(np.cross(e1, e2))
    if g[1] > 0: g = -g                               # передняя полусфера (лицо смотрит в −y)
    a0, b0 = a0 / 1000, b0 / 1000
    return nrm(a0 * e1 + b0 * e2 + math.sqrt(R_EYE ** 2 - a0 ** 2 - b0 ** 2) * g)
EYE_OBJ = {k: bpy.data.objects[k] for k in EYEP}
def eye_state():
    bpy.context.view_layer.update(); out = {}
    for k, o in EYE_OBJ.items():
        M = np.array(o.matrix_world); out[k] = (M[:3, 3].copy(), nrm(M[:3, :3] @ pupil_local(k)))
    return out
def pitch_of(d): return math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))   # + вверх
def yaw_of(d): return math.degrees(math.atan2(d[0], -d[1]))                       # + к левому борту (+x)
def gaze_target(es):
    Eg = b2g((es['eyeA'][0] + es['eyeB'][0]) / 2)
    return g2b([Eg[0], PRM.get('ground_y', 0.0), Eg[2] + PRM['gaze_dist']])
if PRM.get('gaze', False):
    build(H); apply_pose(); es = eye_state()
    REP['gaze_before'] = {k: {'pitch_deg': pitch_of(d), 'yaw_deg': yaw_of(d)} for k, (c, d) in es.items()}
    log('взгляд до правки:', {k: (round(v['pitch_deg'], 1), round(v['yaw_deg'], 1)) for k, v in REP['gaze_before'].items()}, 'наклон головы %.1f°' % PRM['head_pitch'])
    for it in range(8):
        build(H); apply_pose(); es = eye_state(); T = gaze_target(es); E = (es['eyeA'][0] + es['eyeB'][0]) / 2
        want = pitch_of(T - E); cur = np.mean([pitch_of(d) for c, d in es.values()])
        err = cur - PRM['eye_down'] - want             # голова берёт всё, кроме eye_down (глаза опущены относительно головы)
        PRM['head_pitch'] += err
        if abs(err) < 0.05: break
    log('взгляд: цель %.0f м впереди на земле, угол вниз %.1f°, глаза ниже оси головы на %.1f°, наклон головы %.2f° (итераций %d)' % (PRM['gaze_dist'], -want, PRM['eye_down'], PRM['head_pitch'], it + 1))
    # волосы (пучок и пряди) не входят в подголовник: если мешают — голова наклоняется вперёд ровно до зазора, остальное — глазами
    HAIR = [bpy.data.objects[n] for n in ('bun', 'bunhair', 'scalp') if n in bpy.data.objects]
    def hair_clear():
        build(H); apply_pose(); dg = bpy.context.evaluated_depsgraph_get(); P = []
        for o in HAIR:
            oe = o.evaluated_get(dg); M = np.array(oe.matrix_world)
            if o.type == 'MESH':
                me = oe.to_mesh(); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); oe.to_mesh_clear()
            else:
                att = oe.data.attributes['position']; co = np.empty(len(att.data) * 3); att.data.foreach_get('vector', co)
            P.append(co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
        P = np.vstack(P); hy = SK.H['DEF-spine.006'][1]; P = P[P[:, 1] > hy - 0.02]   # затылок и пучок
        d_, _ = sdist(B_BACK, P); return float(d_.min()), len(P)
    hc, npt = hair_clear(); hp_gaze = PRM['head_pitch']
    log('волосы до подголовника при наклоне %.2f°: %.1f мм (точек %d)' % (hp_gaze, hc * 1e3, npt))
    if hc < PRM['hair_gap']:
        a_, b_ = hp_gaze, hp_gaze + 25.0
        PRM['head_pitch'] = b_; assert hair_clear()[0] >= PRM['hair_gap'], 'волосы в подголовнике даже при наклоне +25°'
        for _ in range(12):
            c_ = (a_ + b_) / 2; PRM['head_pitch'] = c_
            if hair_clear()[0] >= PRM['hair_gap']: b_ = c_
            else: a_ = c_
        PRM['head_pitch'] = b_; hc, npt = hair_clear()
        log('голова наклонена вперёд до %.2f° (на %.2f° больше, чем для взгляда): волосы — подголовник %.1f мм' % (b_, b_ - hp_gaze, hc * 1e3))
    REP['hair_to_headrest_mm'] = hc * 1e3
    REP['gaze'] = {'dist_m': PRM['gaze_dist'], 'down_deg': -want, 'eye_down_deg': PRM['eye_down'], 'head_pitch_deg': PRM['head_pitch']}
ast, lst = build(H); apply_pose(); V = body_co()
# распределение касания спинки по высоте
zb = REST[BACKV][:, 2]; db, _ = sdist(B_BACK, V[BACKV])
bands = {}
xb = np.abs(REST[BACKV][:, 0])
for lo_, hi_, nm in ((0.75, 0.95, 'ягодицы'), (0.95, 1.10, 'поясница'), (1.10, 1.28, 'грудной'), (1.28, 1.48, 'лопатки')):
    for side_, mm_ in (('центр', xb < 0.09), ('бока', xb >= 0.09)):
        m = (zb >= lo_) & (zb < hi_) & mm_; bands[nm + ' ' + side_] = round(float(db[m].min()) * 1e3, 1) if m.any() else None
log('спинка по высоте (мин. зазор кожа — обивка, мм):', bands)
REP['hip_G'] = b2g(H).round(4).tolist(); REP['back_bands_mm'] = bands; REP['spine'] = [PRM['pelvis'], PRM['sp1'], PRM['sp2'], PRM['sp3']]
ds_all, _ = sdist(B_CUSH, V[SEATV]); zs = REST[SEATV][:, 2]
REP['cush_pen_mm'] = {nm: round(float(ds_all[(zs >= a) & (zs < b)].min()) * 1e3, 1) for a, b, nm in ((0.45, 0.6, 'колено'), (0.6, 0.72, 'бедро низ'), (0.72, 0.85, 'бедро верх'), (0.85, 1.0, 'ягодицы'))}
log('подушка по зонам (мин. знаковое расстояние кожи, мм):', REP['cush_pen_mm'])
for s in ('L', 'R'):
    a = ast[s]; l = lst[s]
    elbow = 180 - ang(a['a'], a['b'])
    knee = 180 - ang(l['a'], l['b'])
    log('рука %s: досягаемость %.3f  локоть %.1f°  закрутка кисти %.1f°' % (s, a['reach'], elbow, math.degrees(a['tau'])))
    log('нога %s: досягаемость %.3f  колено %.1f°  закрутка стопы %.1f°  %s' % (s, l['reach'], knee, math.degrees(l['tau']), {k: v for k, v in l.items() if k in ('pad_t', 'heel_above_floor_m')}))
    REP['arm_' + s] = {'reach': a['reach'], 'elbow_deg': elbow, 'tau_deg': math.degrees(a['tau'])}
    REP['leg_' + s] = {'reach': l['reach'], 'knee_deg': knee, 'tau_deg': math.degrees(l['tau'])}
    # запястье: угол кисти к предплечью (сгиб/разгиб и отклонение)
    nH = 'DEF-hand.' + s; nF1 = 'DEF-forearm.%s.001' % s
    Rf, Rh = SK.Rw[nF1], SK.Rw[nH]; R0f, R0h = SK.R0(nF1), SK.R0(nH)
    rel = (Rf @ R0f.T).T @ (Rh @ R0h.T)              # поворот кисти относительно предплечья (от покоя)
    d0 = np.array(MS[s]['d0']); p0 = np.array(MS[s]['p0']); r0 = np.array(MS[s]['r0'])
    dd = rel @ d0
    flex = math.degrees(math.atan2(dd @ p0, dd @ d0)); dev = math.degrees(math.atan2(dd @ r0, dd @ d0))
    log('  запястье %s: сгиб к ладони %+.1f°, отклонение к большому пальцу %+.1f°' % (s, flex, dev))
    REP['wrist_' + s] = {'flex_deg': flex, 'radial_dev_deg': dev}
    # голеностоп: тыльное сгибание относительно покоя
    nS1 = 'DEF-shin.%s.001' % s; nFt = 'DEF-foot.' + s
    relf = (SK.Rw[nS1] @ SK.R0(nS1).T).T @ (SK.Rw[nFt] @ SK.R0(nFt).T)
    t0 = np.array([0, -1.0, 0]); tt = relf @ t0
    dors = math.degrees(math.atan2(tt[2], -tt[1]))
    log('  голеностоп %s: тыльное сгибание %+.1f° (носок вверх относительно голени, от покоя)' % (s, dors))
    REP['ankle_' + s] = {'dorsiflex_deg': dors}
if PRM.get('fingers', False):

    # ---------------- пальцы: обхват обода до касания (по сетке кисти, деформация как у тела) ----------------
    def spoke_sdf(P):
        out = np.full(len(P), 9.0)
        for a_ in (28, 152, 270):
            a_ = math.radians(a_); dv = math.cos(a_) * E1 + math.sin(a_) * UB; side_ = nrm(np.cross(dv, NWB))
            A_ = HUB + dv * 0.074 - NWB * 0.024; B_ = HUB + dv * (WR - 0.010) - NWB * 0.002; L_ = np.linalg.norm(B_ - A_); u_ = (B_ - A_) / L_
            Q_ = P - A_; t_ = np.clip(Q_ @ u_ / L_, 0, 1); C_ = A_ + np.outer(t_ * L_, u_); R_ = P - C_
            w_ = 0.5 * (0.030 if a_ > math.pi else 0.022) * (1 - 0.35 * t_)
            qs, qn = np.abs(R_ @ side_) - w_, np.abs(R_ @ NWB) - 0.0055
            out = np.minimum(out, np.sqrt(np.maximum(qs, 0) ** 2 + np.maximum(qn, 0) ** 2) + np.minimum(np.maximum(qs, qn), 0))
        return out
    def wheel_sdf(P): return np.minimum(torus_sdf(P, HUB, NWB, WR, TR), spoke_sdf(P))

    def make_part(side):
        keep = [gi[n] for n in names if n.endswith('.' + side) and n.startswith(('DEF-hand', 'DEF-palm', 'DEF-f_', 'DEF-thumb'))] + [gi['DEF-forearm.%s.001' % side]]
        mask = np.isin(DOM, keep)
        me = body.data.copy(); ob = bpy.data.objects.new('tmp_hand_' + side, me); sc.collection.objects.link(ob)
        bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(~mask)[0]], context='VERTS'); bm.to_mesh(me); bm.free()
        for g in body.vertex_groups: ob.vertex_groups.new(name=g.name)
        md = ob.modifiers.new('arm', 'ARMATURE'); md.object = ny; md.use_deform_preserve_volume = True
        return ob, DOM[mask]
    for md in body.modifiers:
        if md.type == 'ARMATURE': md.show_viewport = False
    HANDS = {s: make_part(s) for s in ('L', 'R')}
    GAP = PRM['finger_gap']; FREP = {}

    def eval_hand(s):
        build(H); apply_pose(); return body_co(HANDS[s][0])

    def seg_mask(s, f, ks):
        dom = HANDS[s][1]; return np.isin(dom, [gi['DEF-%s.%s.%s' % (f, k, s)] for k in ks])

    def wrap(s, bones, segs, lims, w):
        """Сгиб по синергии (суставы вместе, в пропорции w) до касания обода; фаланга, коснувшаяся обода, останавливается
        вместе с суставами ближе к ладони, дальние продолжают сгибаться (обхват, как у живой кисти)."""
        nb = len(bones); th = [0.0] * nb; act = [True] * nb
        def clr(v):
            for b_, t_ in zip(bones, v): FING[s][b_] = t_
            V_ = eval_hand(s); return [float(wheel_sdf(V_[m]).min()) if m.any() else 9.0 for m in segs]
        c = clr(th)
        if min(c) < GAP: return th, c, 'упор в начале'
        for _ in range(nb + 1):
            if not any(act): break
            def at(k_): return [min(lims[j][1], th[j] + w[j] * k_) if act[j] else th[j] for j in range(nb)]
            hi_s = max((lims[j][1] - th[j]) / w[j] for j in range(nb) if act[j])
            if min(clr(at(hi_s))) >= GAP: a_ = hi_s
            else:
                a_, b_ = 0.0, hi_s
                for _ in range(11):
                    c_ = (a_ + b_) / 2
                    if min(clr(at(c_))) >= GAP: a_ = c_
                    else: b_ = c_
            th = at(a_); c = clr(th)
            kmax = max([j for j in range(nb) if c[j] < GAP + 0.0003], default=-1)
            for j in range(nb):
                if j <= kmax or th[j] >= lims[j][1] - 1e-6: act[j] = False
        c = clr(th)
        return th, c, 'касание фаланг %s' % [j + 1 for j in range(nb) if c[j] < GAP + 0.0003]

    SYN = PRM.get('syn', [1.0, 1.15, 0.8])          # ОЦЕНКА: доли сгиба ПФС : ПМФС : ДМФС при обхвате цилиндра
    for s in ('L', 'R'):
        for f in ('f_index', 'f_middle', 'f_ring', 'f_pinky'):
            bones = ['DEF-%s.%s.%s' % (f, k, s) for k in ('01', '02', '03')]
            th, c, st_ = wrap(s, bones, [seg_mask(s, f, (k,)) for k in ('01', '02', '03')], [PRM['flex_lim'][k] for k in ('01', '02', '03')], SYN)
            FREP['%s.%s' % (f, s)] = ([round(t, 1) for t in th], [round(x * 1e3, 2) for x in c], st_)
    # большой палец: одинаково на обеих руках (зеркально); знаки осей правой кисти — по положению кончика (FK)
    T1 = {s: 'DEF-thumb.01.%s' % s for s in 'LR'}; T23 = {s: ['DEF-thumb.02.%s' % s, 'DEF-thumb.03.%s' % s] for s in 'LR'}
    def tip(s): build(H); return SK.tail('DEF-thumb.03.%s' % s).copy()
    for s in 'LR': FING[s][T1[s]] = (0.0, 0.0); FING[s][T23[s][0]] = 0.0; FING[s][T23[s][1]] = 0.0
    p0 = {s: tip(s) for s in 'LR'}; SGN = []
    for idx in (0, 1):
        v = [0.0, 0.0]; v[idx] = 20.0
        for s in 'LR': FING[s][T1[s]] = tuple(v)
        dL, dR = tip('L') - p0['L'], tip('R') - p0['R']
        SGN.append(1 if (dL * np.array([-1, 1, 1])) @ dR > 0 else -1)
    log('большой палец: знаки (сгиб, отведение) правой кисти относительно левой', SGN)
    TL = PRM.get('thumb_lim', [[0, 60], [0, 80]]); TS = PRM.get('thumb_syn', [1.0, 0.9])
    best = None
    for fl in PRM['thumb_flex']:
        for ab in PRM['thumb_abd']:
            sc_, res = [], {}
            for s in 'LR':
                FING[s][T1[s]] = (fl, ab) if s == 'L' else (fl * SGN[0], ab * SGN[1])
                th, c, st_ = wrap(s, T23[s], [seg_mask(s, 'thumb', ('02',)), seg_mask(s, 'thumb', ('03',))], TL, TS)
                V_ = eval_hand(s); sd_ = wheel_sdf(V_[seg_mask(s, 'thumb', ('01', '02', '03'))])
                if sd_.min() < GAP - 1e-5: sc_ = None; break
                sc_.append(int((sd_ < 0.002).sum())); res[s] = th
            if sc_ is None: continue
            if best is None or min(sc_) > best[0]: best = (min(sc_), fl, ab, res, sc_)
    if best:
        for s in 'LR':
            FING[s][T1[s]] = (best[1], best[2]) if s == 'L' else (best[1] * SGN[0], best[2] * SGN[1])
            for b_, t_ in zip(T23[s], best[3][s]): FING[s][b_] = t_
        FREP['thumb'] = {'flex_abd': (best[1], best[2]), 'L_02_03': [round(t, 1) for t in best[3]['L']], 'R_02_03': [round(t, 1) for t in best[3]['R']], 'touch_2mm_LR': best[4]}
    for s in ('L', 'R'):
        V_ = eval_hand(s); sd_ = wheel_sdf(V_)
        FREP['hand_' + s] = {'min_mm': round(float(sd_.min()) * 1e3, 2), 'touch_lt1mm': int((sd_ < 0.001).sum()), 'pen_lt0': int((sd_ < 0).sum())}
        log('кисть %s: мин. зазор до обода/спиц %.2f мм, вершин в касании (<1 мм) %d, с проникновением %d' % (s, sd_.min() * 1e3, (sd_ < 0.001).sum(), (sd_ < 0).sum()))
    for n, v in FREP.items(): log('  ', n, v)
    REP['fingers'] = {k: v for k, v in FREP.items()}
    REP['FING'] = {s: {k: v for k, v in d.items()} for s, d in FING.items()}
    for s in ('L', 'R'): bpy.data.objects.remove(HANDS[s][0])
    for md in body.modifiers:
        if md.type == 'ARMATURE': md.show_viewport = True
    build(H); apply_pose()
if PRM.get('gaze', False):
    # ---- глаза: точно на цель (поворот яблока вокруг центра; остаток после наклона головы) ----
    build(H); apply_pose(); es = eye_state(); T = gaze_target(es); GREP = {}
    for k, o in EYE_OBJ.items():
        c, d = es[k]; Rm = rot_between(d, nrm(T - c)); A = np.eye(4); A[:3, :3] = Rm; A[:3, 3] = c - Rm @ c
        GREP[k] = {'eye_turn_deg': ang(d, nrm(T - c))}
        o.matrix_world = Matrix((A @ np.array(o.matrix_world)).tolist())
    es = eye_state()
    # ---- проверка линии взгляда: непрозрачные детали кабины, лобовое стекло, своё лицо (веки), голова у подголовника ----
    def bvh_map(objs):
        V, F, I, off = [], [], [], 0
        for j, o in enumerate(objs):
            M = np.array(o.matrix_world); co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co)
            V.append(co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]); o.data.calc_loop_triangles()
            t = np.empty(len(o.data.loop_triangles) * 3, int); o.data.loop_triangles.foreach_get('vertices', t)
            F.append(t.reshape(-1, 3) + off); I.append(np.full(len(t) // 3, j)); off += len(co) // 3
        return BVHTree.FromPolygons(np.vstack(V).tolist(), np.vstack(F).tolist(), epsilon=0.0), np.concatenate(I)
    WS = [o for o in CAB if '569-95-82311' in o.name]; assert len(WS) == 1
    OPQ = [o for o in CAB if not any(m is not None and m.name == 'glass' for m in o.data.materials)]
    b_ws, _ = bvh_map(WS); b_op, op_id = bvh_map(OPQ)
    Vb = body_co(); body.data.calc_loop_triangles(); tb = np.empty(len(body.data.loop_triangles) * 3, int); body.data.loop_triangles.foreach_get('vertices', tb)
    b_body = BVHTree.FromPolygons(Vb.tolist(), tb.reshape(-1, 3).tolist(), epsilon=0.0)
    for k, (c, d) in es.items():
        r = GREP[k]; p0 = c + d * (R_EYE + 0.0003)
        r['pitch_deg'] = pitch_of(d); r['yaw_deg'] = yaw_of(d)
        r['face_block'] = b_body.ray_cast(Vector(p0), Vector(d), 2.0)[0] is not None
        # раскрытие век по линии взгляда: угол от центра зрачка до края века вверх и вниз (лучи параллельно взгляду)
        upv = nrm(np.array([0, 0, 1.0]) - d[2] * d)          # «вверх» поперёк линии взгляда
        for nm_, sgn in (('lid_up_deg', 1), ('lid_lo_deg', -1)):
            th_hit = None
            for th in np.arange(0.0, 40.01, 0.5):
                tt = math.radians(th); q = c + (d * math.cos(tt) + upv * sgn * math.sin(tt)) * (R_EYE + 0.0003)
                if b_body.ray_cast(Vector(q), Vector(d), 2.0)[0] is not None: th_hit = th; break
            r[nm_] = th_hit
        hw = b_ws.ray_cast(Vector(p0), Vector(d), 3.0); ho = b_op.ray_cast(Vector(p0), Vector(d), 3.0)
        r['windshield_m'] = None if hw[0] is None else hw[3]
        r['opaque_first'] = None if ho[0] is None else (OPQ[op_id[ho[2]]].name, round(ho[3], 3))
        r['clear_view'] = hw[0] is not None and (ho[0] is None or ho[3] > hw[3])
        if hw[0] is not None:
            seg = [p0 + d * t_ for t_ in np.linspace(0.02, hw[3], 60)]; best_ = (9.0, None)
            for q in seg:
                l_, n_, i_, dd_ = b_op.find_nearest(Vector(q), 0.5)
                if l_ is not None and dd_ < best_[0]: best_ = (dd_, OPQ[op_id[i_]].name)
            r['sightline_clear_m'] = (round(best_[0], 3), best_[1])
            r['glass_hit_G'] = b2g(np.array(hw[0])).round(3).tolist()
        r['ground_ahead_m'] = float((b2g(c)[1] - PRM.get('ground_y', 0.0)) / max(1e-6, -d[2]) * math.hypot(d[0], d[1]))
    cA, dA = es['eyeA']; cB, dB = es['eyeB']; w_ = np.cross(dA, dB)
    miss = abs((cB - cA) @ w_) / max(np.linalg.norm(w_), 1e-9)
    GREP['vergence_miss_mm'] = miss * 1e3
    hd = DOM == gi['DEF-spine.006']; dh, _ = sdist(B_BACK, Vb[hd][::3])
    bun = bpy.data.objects['bun']; Mb_ = np.array(bun.matrix_world); cb_ = np.empty(len(bun.data.vertices) * 3); bun.data.vertices.foreach_get('co', cb_)
    db_, _ = sdist(B_BACK, cb_.reshape(-1, 3) @ Mb_[:3, :3].T + Mb_[:3, 3])
    GREP['head_to_back_mm'] = float(dh.min() * 1e3); GREP['bun_to_back_mm'] = float(db_.min() * 1e3)
    GREP['neck_flex_deg'] = PRM['head_pitch'] - (PRM['pelvis'] + PRM['sp1'] + PRM['sp2'] + PRM['sp3'])
    GREP['hair_to_back_mm'] = hair_clear()[0] * 1e3
    for k, v in GREP.items(): log('взгляд', k, v)
    REP['gaze_check'] = GREP
if PRM.get('leg_check', False):
    # ---- открытая кожа голени и стопы: лучи от кожи наружу по нормали; попадание в сапог/штанину/ленту = закрыто ----
    for o in GAR:
        for md in o.modifiers:
            if md.type == 'ARMATURE': md.show_viewport = True
    COVER = [o for o in GAR if o.name.startswith(('g_boot', 'g_trouser', 'g_legtape', 'g_stitch_trouser', 'g_seam_trouser'))]
    LEG = region('DEF-shin', 'DEF-foot', 'DEF-toe') & (REST[:, 2] < 0.45)
    def eval_mesh(o):
        dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh(); M = np.array(o.matrix_world)
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('vertices', t)
        try:
            nr = np.empty(len(me.vertices) * 3); me.vertex_normals.foreach_get('vector', nr)
        except Exception:
            nr = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('normal', nr)
        nr = nr.reshape(-1, 3) @ M[:3, :3].T; oe.to_mesh_clear(); return co, t.reshape(-1, 3), nr
    def leg_state():
        bpy.context.view_layer.update(); V_, F_, I_, off = [], [], [], 0
        for j, o in enumerate(COVER):
            co, t, _ = eval_mesh(o); V_.append(co); F_.append(t + off); I_.append(np.full(len(t), j)); off += len(co)
        bv = BVHTree.FromPolygons(np.vstack(V_).tolist(), np.vstack(F_).tolist(), epsilon=0.0); ids = np.concatenate(I_)
        co, _, nr = eval_mesh(body); idx = np.nonzero(LEG)[0]; exp_ = np.zeros(len(idx), bool)
        for k_, i in enumerate(idx):
            n_ = nr[i] / max(np.linalg.norm(nr[i]), 1e-9)
            exp_[k_] = bv.ray_cast(Vector(co[i] + n_ * 0.0003), Vector(n_), 0.08)[0] is None
        return idx, exp_, co
    pp_ = ny.data.pose_position; ny.data.pose_position = 'REST'; idx, e_rest, co_r = leg_state(); ny.data.pose_position = pp_
    idx, e_pose, co_p = leg_state()
    newly = e_pose & ~e_rest
    LREP = {'skin_verts': int(len(idx)), 'exposed_rest': int(e_rest.sum()), 'exposed_pose': int(e_pose.sum()), 'newly_exposed': int(newly.sum())}
    for s in 'LR':
        ms = (REST[idx, 0] > 0) if s == 'L' else (REST[idx, 0] < 0)
        LREP['newly_exposed_' + s] = int((newly & ms).sum())
        if (newly & ms).any(): LREP['newly_exposed_rest_z_' + s] = [round(float(REST[idx][newly & ms][:, 2].min()), 3), round(float(REST[idx][newly & ms][:, 2].max()), 3)]
    # сапоги против кабины (пол, педали, консоль): пересечения треугольников
    b_cab, cab_id = bvh_map(CAB) if 'bvh_map' in dir() else (None, None)
    if b_cab is not None:
        for s in 'LR':
            n_ = 0
            for o in [o for o in GAR if o.name.startswith('g_boot') and o.name.endswith('_' + s)]:
                co, t, _ = eval_mesh(o); bo = BVHTree.FromPolygons(co.tolist(), t.tolist(), epsilon=0.0); ov = bo.overlap(b_cab); n_ += len(ov)
                if ov: LREP.setdefault('boot_cab_' + s, set()).update(CAB[cab_id[j]].name for _, j in ov)
            LREP['boot_cab_pairs_' + s] = n_
        for s in 'LR':
            if 'boot_cab_' + s in LREP: LREP['boot_cab_' + s] = sorted(LREP['boot_cab_' + s])[:8]
    log('голень и стопа: открытая кожа', LREP)
    REP['leg_cover'] = LREP
bpy.ops.wm.save_as_mainfile(filepath=OUT)
json.dump(REP, open(OUT + '.json', 'w'), ensure_ascii=False, indent=1, default=float)
log('СОХРАНЕНО', OUT)
