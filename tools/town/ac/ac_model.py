"""Наружный блок кондиционера по реальному образцу (сплит-система 3,5 кВт, корпус 800 × 550 × 300 мм): гнутый стальной корпус с проёмом
вентилятора, решётка из колец и спиц, трёхлопастная крыльчатка, теплообменник с ламелями, вентили и изолированная трасса петлёй в стену,
кронштейны с косынками и анкерами, резиновые опоры. Запекание: цвет с пылью, потёками и ржавчиной, шероховатость, нормаль.
Оси: x — вдоль стены, y — вверх, z — от стены; стена z = 0, середина корпуса по высоте y = 0.
python3 ac_model.py <куда> [размер атласа]"""
import bpy, bmesh, sys, os, math, numpy as np
from mathutils import Vector, Matrix
OUT = sys.argv[1]; RES = int(sys.argv[2]) if len(sys.argv) > 2 else 2048
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/.."); import glbw
os.makedirs(OUT, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True)
pi = math.pi; S = bpy.context.scene; OB = {}
FX, FR = -0.12, 0.212                                    # ось и радиус проёма вентилятора
ZB, ZF = 0.055, 0.350                                    # тыл и лицо корпуса
def obj(name, bm, mat, smooth=35):
    me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); OB.setdefault(mat, []).append(o)
    for p in me.polygons: p.use_smooth = True
    o["ang"] = smooth; return o
def box(mat, size, pos, b=0.002, seg=2, rot=(0, 0, 0), name="b"):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if b > 0: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(b, min(size) * .45), segments=seg, affect='EDGES', profile=.5)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(pos) @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X') @ Matrix.Rotation(rot[2], 4, 'Z'), verts=bm.verts); return obj(name, bm, mat)
def cyl(mat, r, a, b, n=16, bev=0.0, r2=None, name="c"):
    a, b = Vector(a), Vector(b); d = b - a; bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=d.length)
    if bev > 0: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if len(e.link_faces) == 2 and max(len(f.verts) for f in e.link_faces) > 4], offset=bev, segments=2, affect='EDGES')
    bmesh.ops.transform(bm, matrix=Matrix.Translation((a + b) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4(), verts=bm.verts); return obj(name, bm, mat)
def curve(P, n=10):                                      # сглаженная ломаная (Катмулл — Ром)
    P = [Vector(p) for p in P]; Q = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; o = []
    for i in range(1, len(Q) - 2):
        for k in range(n):
            t = k / n; a, b, c, d = Q[i - 1:i + 3]; o.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return o + [P[-1]]
def tube(mat, P, r, n=10, closed=False, name="t"):       # r — число или функция пути
    P = [Vector(p) for p in P]; bm = bmesh.new(); R = []; m = len(P); up = None; s = 0
    for i, p in enumerate(P):
        d = (P[(i + 1) % m] - P[i - 1]) if closed or 0 < i < m - 1 else (P[1] - P[0] if i == 0 else P[-1] - P[-2]); d.normalize()
        if up is None: up = d.orthogonal().normalized()
        up = (up - d * up.dot(d)).normalized(); q = d.cross(up); s += (p - P[i - 1]).length if i else 0; rr = r(s) if callable(r) else r
        R.append([bm.verts.new(p + up * math.cos(k * math.tau / n) * rr + q * math.sin(k * math.tau / n) * rr) for k in range(n)])
    for i in range(m if closed else m - 1):
        A, B = R[i], R[(i + 1) % m]; o = 0
        if closed and i == m - 1: o = min(range(n), key=lambda j: (A[0].co - B[j].co).length)
        for k in range(n): bm.faces.new((A[k], A[(k + 1) % n], B[(k + 1 + o) % n], B[(k + o) % n]))
    if not closed: bm.faces.new(R[0][::-1]); bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return obj(name, bm, mat, 60)
def lathe(mat, prof, pos, n=64, name="l"):               # профиль (r, z) вокруг оси z
    bm = bmesh.new(); R = [[bm.verts.new((pos[0] + r * math.cos(k * math.tau / n), pos[1] + r * math.sin(k * math.tau / n), pos[2] + z)) for k in range(n)] for r, z in prof]
    for A, B in zip(R, R[1:]):
        for k in range(n): bm.faces.new((A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return obj(name, bm, mat, 50)
def cut(o, *tools):
    for t in tools:
        m = o.modifiers.new("b", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.object = t
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
    for t in tools:
        for L in OB.values():
            if t in L: L.remove(t)
        bpy.data.objects.remove(t)
def screw(x, y, z, ax='z', r=0.0045):
    d = {'z': (0, 0, 1), 'x': (1, 0, 0), '-x': (-1, 0, 0), 'y': (0, 1, 0)}[ax]; p = Vector((x, y, z)); v = Vector(d); cyl("atlas_zinc", r * 1.35, p, p + v * 0.001, 14); cyl("atlas_zinc", r, p, p + v * 0.0032, 12, 0.0009)
    q = v.orthogonal().normalized(); w = v.cross(q)
    for u in (q, w): a = p + v * 0.0033; tube("dark", [a - u * r * .6, a + u * r * .6], 0.0006, 4)

# ---------- корпус: гнутый лист 3 мм со скруглёнными рёбрами ----------
W, H, D = 0.80, 0.548, ZF - ZB; zc = (ZB + ZF) / 2
def shell(w, h, d, r):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(w, h, d), verts=bm.verts)
    ve = [e for e in bm.edges if abs((e.verts[0].co - e.verts[1].co).y) > h * .9]; bmesh.ops.bevel(bm, geom=ve, offset=r, segments=6, affect='EDGES', profile=.5)
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > 1.2], offset=.003, segments=2, affect='EDGES'); bmesh.ops.translate(bm, vec=(0, 0, zc), verts=bm.verts); return bm
case = obj("case", shell(W, H, D, .022), "atlas_case"); inner = obj("inner", shell(W - .006, H - .006, D - .006, .019), "x")
hole = cyl("x", FR, (FX, 0, .30), (FX, 0, .40), 96)
back = box("x", (.62, .46, .10), (-.06, 0, ZB), 0); T = [inner, hole, back]
for i in range(13): T.append(box("x", (.10, .011, .150), (-.40, -.19 + i * .0315, zc + .005), .004, 2))                    # щели левого борта: воздух идёт через боковую секцию теплообменника
cut(case, *T)
lathe("atlas_case", [(FR + .020, -.0006), (FR + .015, .0050), (FR + .006, .0078), (FR - .002, .0060), (FR - .006, -.002), (FR - .004, -.030), (FR + .002, -.075), (FR + .010, -.090)], (FX, 0, ZF), 96)      # отбортовка проёма
box("atlas_case", (W + .006, .016, D + .008), (0, H / 2 + .005, zc + .001), .006, 3); box("atlas_case", (W - .09, .003, D - .08), (0, H / 2 + .0135, zc), .0014, 2)              # крышка с выштамповкой
for x in (-.385, 0.02, .385): screw(x, H / 2 + .004, ZF + .0045)
for sx in (-1, 1):
    for z in (.12, .29): screw(sx * (W / 2 + .003), H / 2 + .003, z, 'x' if sx > 0 else '-x')
box("atlas_case", (W + .004, .030, D + .004), (0, -H / 2 + .010, zc), .005, 3)                                             # поддон
for i in range(11): box("atlas_case", (.205, .0085, .0046), (.262, .190 - i * .0215, ZF + .0008), .0021, 2)              # выштамповки на правой половине лица
box("atlas_case", (.216, .0025, .004), (.262, -.070, ZF), .001, 1)
box("atlas_case", (.0022, H - .05, .004), (.128, 0, ZF - .0006), .0008, 1); box("dark", (.0012, H - .05, .003), (.1300, 0, ZF - .0012), 0)                       # стык лицевой и правой панелей
for p in ((-.375, .235), (.118, .235), (-.375, -.225), (.118, -.225), (.372, .235), (.372, -.225)): screw(p[0], p[1], ZF)
box("atlas_label", (.092, .128, .0006), (.262, -.145, ZF + .0004), 0); box("atlas_label2", (.030, .026, .0006), (.150, .232, ZF + .0004), 0)
# правый борт: крышка клемм и вентилей, ручка
box("atlas_case", (.030, .245, .165), (W / 2 + .012, .055, .175), .010, 3); box("dark", (.012, .018, .080), (W / 2 + .0235, .135, .175), .005, 2); screw(W / 2 + .027, -.045, .175, 'x')
box("atlas_case", (.006, .125, .150), (W / 2 + .001, -.150, .165), .002, 2)
# ---------- решётка: кольца и спицы, чуть выпуклые ----------
dome = lambda r: ZF + .010 + .016 * (1 - (r / FR) ** 2)
for i in range(15):
    r = .036 + i * .0124; n = 28 + i * 4; tube("wire", [(FX + r * math.cos(k * math.tau / n), r * math.sin(k * math.tau / n), dome(r)) for k in range(n)], .0014, 5, True)
for a in range(10):
    c, s = math.cos(a * math.tau / 10 + .31), math.sin(a * math.tau / 10 + .31); tube("wire", [(FX + r * c, r * s, dome(r) - .0022 if r < .214 else ZF + .003) for r in (.018, .07, .12, .17, .205, .222)], .0019, 6)
    if a % 2 == 0: cyl("wire", .0085, (FX + .226 * c, .226 * s, ZF), (FX + .226 * c, .226 * s, ZF + .003), 12); screw(FX + .226 * c, .226 * s, ZF + .002, r=.0035)
cyl("wire", .034, (FX, 0, dome(0) - .004), (FX, 0, dome(0) + .003), 28, .0015)
# ---------- нутро: двигатель на стойке, диффузор ----------
cyl("dark", .055, (FX, 0, .135), (FX, 0, .205), 24, .006); box("steel", (.060, .50, .004), (FX, 0, .132), .001); cyl("steel", .006, (FX, 0, .20), (FX, 0, .262), 10)
box("dark", (.004, .52, .27), (.150, 0, zc), 0)                                                                          # перегородка к компрессору
# ---------- теплообменник: тыл и левый борт ----------
def slab(size, pos, uvax):
    o = box("fins", size, pos, 0); o["fins"] = uvax; return o
slab((.60, .455, .022), (-.07, 0, ZB + .020), 'x'); slab((.022, .455, .20), (-.372, 0, zc - .010), 'z')
for i in range(17): y = -.205 + i * .0256; tube("copper", [(.232, y - .0064, ZB + .020), (.246, y - .0055, ZB + .020), (.250, y, ZB + .020), (.246, y + .0055, ZB + .020), (.232, y + .0064, ZB + .020)], .0036, 6)
for i in range(12): x = -.36 + i * .054; tube("wire", [(x, -.232, ZB - .001), (x, .232, ZB - .001)], .0011, 4)                             # сетка на тыльной стороне
for i in range(9): y = -.21 + i * .0525; tube("wire", [(-.37, y, ZB - .003), (.25, y, ZB - .003)], .0011, 4)
# ---------- вентили и трасса ----------
xv = W / 2 + .004
for y, r in ((-.118, .0095), (-.176, .0070)):
    cyl("brass", r * 1.45, (xv, y, .150), (xv + .026, y, .150), 6, .0008); cyl("brass", r * 1.15, (xv + .024, y, .150), (xv + .036, y, .150), 14, .001); cyl("brass", r * 1.6, (xv + .012, y, .150), (xv + .012, y, .186), 6, .001)      # колпачок штока
    cyl("brass", r * 1.7, (xv + .012, y - .002, .150), (xv + .012, y - .030, .150), 6, .001)                                         # гайка вальцовки
    tube("copper", curve([(xv + .012, y - .028, .150), (xv + .012, y - .045, .150)]), r * .55, 10)
wrap = lambda s: .0225 + .0016 * ((s / .034) % 1.0) + .0006 * math.sin(s * 91)                                                       # обмотка лентой внахлёст
tube("foam", curve([(xv + .012, -.150, .150), (xv + .013, -.190, .149), (.440, -.225, .144)]), .0125, 12); tube("foam", curve([(xv + .012, -.206, .152), (.426, -.222, .150), (.446, -.240, .148)]), .0095, 12)
P = curve([(.4405, -.212, .146), (.447, -.262, .141), (.455, -.318, .121), (.462, -.348, .082), (.465, -.338, .046), (.465, -.300, .024), (.465, -.272, .006), (.465, -.262, -.02)], 26); tube("tape", P, wrap, 18)
cyl("atlas_zinc", .040, (.465, -.268, .0), (.465, -.268, .007), 32, .0025); lathe("foam", [(.0405, 0), (.037, .010), (.030, .016), (.024, .017)], (.465, -.268, 0), 28)      # фланец гильзы и пена
tube("strap", [(.4405 + .026 * math.cos(k * math.tau / 18), -.230, .1455 + .026 * math.sin(k * math.tau / 18)) for k in range(18)], .0022, 4, True)
# ---------- кронштейны ----------
for sx in (-.275, .275):
    y = -H / 2 - .034
    box("atlas_br", (.040, .0035, .420), (sx, y, .212), .001); box("atlas_br", (.0035, .038, .420), (sx - .01825, y - .019, .212), .001)            # уголок-полка
    box("atlas_br", (.040, .330, .0035), (sx, y - .160, .0025), .001); box("atlas_br", (.0035, .330, .036), (sx - .01825, y - .160, .020), .001)      # уголок на стене
    bm = bmesh.new(); V = [bm.verts.new(p) for p in ((sx - .0165, y - .003, .030), (sx - .0165, y - .003, .290), (sx - .0165, y - .250, .030))]; F = bm.faces.new(V); G2 = bmesh.ops.extrude_face_region(bm, geom=[F]); bmesh.ops.translate(bm, vec=(.003, 0, 0), verts=[v for v in G2['geom'] if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); g = obj("kos", bm, "atlas_br")
    cut(g, cyl("x", .034, (sx - .04, y - .075, .100), (sx + .02, y - .075, .100), 28)); tube("weld", curve([(sx - .0155, y - .006, .032), (sx - .0155, y - .0065, .12), (sx - .0155, y - .0055, .288)], 8), lambda s: .0026 + .0007 * math.sin(s * 900), 6)
    for yy in (-.045, -.290):
        p = Vector((sx + .004, y + yy, .0042)); cyl("atlas_zinc", .0125, p, p + Vector((0, 0, .0018)), 20); cyl("atlas_zinc", .0085, p + Vector((0, 0, .0018)), p + Vector((0, 0, .0088)), 6, .0007); cyl("atlas_zinc", .0045, p, p + Vector((0, 0, .0165)), 10)
    box("cap", (.043, .042, .006), (sx - .0005, y - .0185, .424), .0025)
    for z in (.095, .320):
        cyl("rubber", .019, (sx, y + .0015, z), (sx, y + .0190, z), 20, .003); box("atlas_br", (.052, .0028, .040), (sx, y + .0205, z), .001); cyl("atlas_zinc", .0105, (sx, y - .0035, z), (sx, y - .0018, z), 16); cyl("atlas_zinc", .0078, (sx, y - .0098, z), (sx, y - .0035, z), 6, .0006); cyl("atlas_zinc", .004, (sx, y - .016, z), (sx, y + .03, z), 8)
cyl("cap", .011, (.05, -H / 2 - .002, .22), (.05, -H / 2 - .028, .22), 16, .002)                                                    # сливной штуцер поддона
# ---------- крыльчатка отдельно (вращается): ось z, начало — ось вентилятора ----------
fan = bmesh.new(); zf = .262
for b in range(3):
    N, M = 14, 9; V = []
    for i in range(N + 1):
        u = i / N; r = .040 + .155 * u; sw = .30 * u * u; wd = math.radians(74 + 18 * math.sin(pi * u)); tw = math.radians(33 - 13 * u)
        for j in range(M + 1):
            t = j / M - .5; a = b * math.tau / 3 + sw + t * wd; z = -t * wd * r * math.tan(tw) * .62 + .006 * math.cos(t * pi); V.append(fan.verts.new((r * math.cos(a), r * math.sin(a), z)))
    for i in range(N):
        for j in range(M): fan.faces.new((V[i * (M + 1) + j], V[i * (M + 1) + j + 1], V[(i + 1) * (M + 1) + j + 1], V[(i + 1) * (M + 1) + j]))
fb = obj("fan_b", fan, "fan"); m = fb.modifiers.new("s", 'SOLIDIFY'); m.thickness = .0026; dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(fb.evaluated_get(dg)); fb.modifiers.clear(); fb.data = me
lathe("fan", [(.0005, .036), (.018, .035), (.034, .030), (.044, .018), (.046, .0), (.046, -.030), (.040, -.031)], (0, 0, 0), 36)

# ---------- сборка сеток ----------
def join(L, name):
    dg = bpy.context.evaluated_depsgraph_get(); bm = bmesh.new()
    for o in L:
        t = o.data; t.transform(o.matrix_world); b2 = bmesh.new(); b2.from_mesh(t)
        for e in b2.edges: e.smooth = e.calc_face_angle(0) < math.radians(o["ang"])
        t2 = bpy.data.meshes.new("t"); b2.to_mesh(t2); b2.free(); t2["f"] = 0; bm.from_mesh(t2)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); return o
def arrays(o, uv=False, uvf=None):
    me = o.data; me.calc_loop_triangles(); lt = np.zeros(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get("loops", lt); vi = np.zeros(len(me.loops), 'i4'); me.loops.foreach_get("vertex_index", vi); co = np.zeros(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    nr = np.zeros(len(me.loops) * 3, 'f4'); me.corner_normals.foreach_get("vector", nr); nr = nr.reshape(-1, 3); V, N = co[vi[lt]], nr[lt]; U = np.zeros((len(lt), 2), 'f4')
    if uv: q = np.zeros(len(me.loops) * 2, 'f4'); me.uv_layers[0].data.foreach_get("uv", q); U = q.reshape(-1, 2)[lt]; U[:, 1] = 1 - U[:, 1]
    if uvf: U = uvf(V, N)
    k = np.round(np.column_stack([V * 2e5, N * 500, U * 2e4])).astype(np.int64); _, ix, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); f = inv.reshape(-1, 3); f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; return V[ix], N[ix], U[ix], f
AT = [m for m in OB if m.startswith("atlas") and "label" not in m]
# ---------- материалы атласа: краска, пыль, потёки, ржавчина ----------
def mat(name, base, rust, dust, img=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    def nd(t, **k):
        n = nt.nodes.new(t)
        for a, b in k.items():
            if a.startswith("i_"): n.inputs[int(a[2:])].default_value = b
            else: setattr(n, a, b)
        return n
    geo = nd("ShaderNodeNewGeometry"); sep = nd("ShaderNodeSeparateXYZ"); L(geo.outputs["Normal"], sep.inputs[0]); pos = nd("ShaderNodeSeparateXYZ"); L(geo.outputs["Position"], pos.inputs[0])
    def noise(scale, det=6, st=(1, 1, 1), off=0.0):
        mp = nd("ShaderNodeMapping"); mp.inputs["Scale"].default_value = st; mp.inputs["Location"].default_value = (off, off, off); L(geo.outputs["Position"], mp.inputs[0]); n = nd("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = det; L(mp.outputs[0], n.inputs["Vector"]); return n.outputs[0]
    def mth(op, a, b=None, c=None, cl=False):
        n = nd("ShaderNodeMath", operation=op, use_clamp=cl)
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    def rng(v, a, b): n = nd("ShaderNodeMapRange", interpolation_type='SMOOTHSTEP'); L(v, n.inputs[0]); n.inputs[1].default_value = a; n.inputs[2].default_value = b; return n.outputs[0]
    def mix(k, a, b):
        n = nd("ShaderNodeMix", data_type='RGBA')
        for i, v in ((0, k), (6, a), (7, b)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            elif isinstance(v, tuple): n.inputs[i].default_value = (*v, 1)
            else: L(v, n.inputs[i])
        return n.outputs[2]
    ao = nd("ShaderNodeAmbientOcclusion", samples=12); ao.inputs["Distance"].default_value = .05; aoc = ao.outputs["AO"]
    if img: ti = nd("ShaderNodeTexImage"); ti.image = bpy.data.images.load(img); tc = nd("ShaderNodeUVMap"); tc.uv_map = "lab"; L(tc.outputs[0], ti.inputs[0]); col = ti.outputs[0]
    else: col = mix(mth('MULTIPLY', noise(3.1, 4), .55), base, tuple(c * .86 for c in base))
    up = mth('MULTIPLY', rng(sep.outputs[1], .35, .95), rng(noise(7, 8), .28, .62)); crev = mth('MULTIPLY', rng(mth('SUBTRACT', 1.0, aoc), .18, .75), rng(noise(16, 6, off=3), .2, .6))
    streak = mth('MULTIPLY', rng(noise(26, 5, (1.0, .045, 1.0), 7), .55, .74), rng(pos.outputs[1], -.10, .29)); streak = mth('MULTIPLY', streak, rng(mth('ABSOLUTE', sep.outputs[1]), .8, .2)); low = mth('MULTIPLY', rng(pos.outputs[1], -.12, -.30), rng(noise(12, 7, off=11), .30, .65))
    d = mth('MULTIPLY', mth('ADD', mth('ADD', mth('MULTIPLY', up, .75), mth('MULTIPLY', crev, .62)), mth('ADD', mth('MULTIPLY', streak, .34), mth('MULTIPLY', low, .38))), dust, cl=True)
    col = mix(d, col, (.150, .118, .082)); rs = mth('MULTIPLY', mth('ADD', rng(noise(38, 9, off=21), .60 - rust * .16, .72 - rust * .13), mth('MULTIPLY', crev, rust * .5)), min(1.0, rust * 1.6), cl=True); rc = mix(noise(70, 5), (.085, .030, .012), (.23, .085, .030)); col = mix(rs, col, rc)
    col = mix(mth('MULTIPLY', rng(mth('SUBTRACT', 1.0, aoc), .1, 1.0), .5), col, (.012, .010, .008)); rough = mth('ADD', mth('ADD', .38, mth('MULTIPLY', d, .5)), mth('MULTIPLY', rs, .45), cl=True)
    em = nd("ShaderNodeEmission"); out = nd("ShaderNodeOutputMaterial"); L(col, em.inputs[0]); L(em.outputs[0], out.inputs[0]); bs = nd("ShaderNodeBsdfPrincipled"); bv = nd("ShaderNodeBevel", samples=8); bv.inputs[0].default_value = .0012
    bu = nd("ShaderNodeBump"); bu.inputs["Strength"].default_value = .25; bu.inputs["Distance"].default_value = .0006; L(mth('ADD', mth('MULTIPLY', noise(420, 2), .35), mth('ADD', mth('MULTIPLY', rs, 1.4), mth('MULTIPLY', noise(5, 2), 6.0))), bu.inputs["Height"]); L(bv.outputs[0], bu.inputs["Normal"]); L(bu.outputs[0], bs.inputs["Normal"])
    return m, dict(col=col, rough=rough, em=em, out=out, bs=bs, nt=nt)
LAB = OUT + "/lab1.png", OUT + "/lab2.png"
def labels():
    from PIL import Image, ImageDraw, ImageFont
    import glob
    def F(z, b=True): return ImageFont.truetype(next(f for f in glob.glob("/usr/share/fonts/truetype/*/*.ttf") if f.endswith("DejaVuSans-Bold.ttf" if b else "DejaVuSans.ttf")), z)
    im = Image.new("RGB", (736, 1024), (226, 226, 222)); d = ImageDraw.Draw(im); d.rectangle((14, 14, 721, 1009), outline=(40, 40, 42), width=5); d.rectangle((14, 14, 721, 150), fill=(28, 62, 118)); d.text((44, 40), "САРЫАРҚА КЛИМАТ", font=F(56), fill=(240, 240, 238)); y = 172
    for t in ("НАРУЖНЫЙ БЛОК  SK-12НБ", "Напряжение        220–240 В ~ 50 Гц", "Мощность охл. / обогр.   3,5 / 3,8 кВт", "Потребляемая мощность     1,10 кВт", "Ток, не более                     7,2 А", "Хладагент  R410A              0,98 кг", "Давление, выс. / низк.   4,2 / 1,5 МПа", "Степень защиты                IPX4", "Масса                                31 кг", "Зав. № 2311-04877        11.2023"): d.text((40, y), t, font=F(33 if t[0] != "Н" or "БЛОК" not in t else 40, "БЛОК" in t), fill=(26, 26, 28)); y += 62; d.line((40, y - 10, 696, y - 10), fill=(120, 120, 120), width=2)
    d.polygon([(110, 830), (40, 960), (180, 960)], fill=(238, 190, 20), outline=(20, 20, 20)); d.polygon([(114, 858), (92, 908), (112, 908), (98, 946), (134, 892), (114, 892), (128, 858)], fill=(20, 20, 20)); d.text((205, 840), "ОСТОРОЖНО!", font=F(42), fill=(170, 30, 24)); d.text((205, 892), "Перед обслуживанием\nотключить питание", font=F(31, False), fill=(26, 26, 28)); im.save(LAB[0])
    im = Image.new("RGB", (512, 444), (205, 206, 204)); d = ImageDraw.Draw(im); d.ellipse((150, 40, 362, 252), outline=(28, 62, 118), width=22)
    for a in range(3): t = a * 2.0944 - .5; d.line((256, 146, 256 + 84 * math.cos(t), 146 + 84 * math.sin(t)), fill=(28, 62, 118), width=30)
    d.text((60, 290), "SARYARQA", font=F(66), fill=(28, 62, 118)); d.text((150, 366), "KLIMAT", font=F(52), fill=(90, 92, 94)); im.save(LAB[1])
labels()
LB = {k: OB.pop(k) for k in ("atlas_label", "atlas_label2")}      # таблички — отдельными текстурами: на атласе текст не прочитать
MS = {"atlas_case": mat("atlas_case", (.70, .695, .665), .10, 1.0), "atlas_br": mat("atlas_br", (.56, .56, .54), .62, .8), "atlas_zinc": mat("atlas_zinc", (.42, .42, .41), .30, .7)}
parts = []
for k in AT:
    for o in OB[k]:
        me = o.data; me.materials.clear(); me.materials.append(MS[k][0]); lu = me.uv_layers.new(name="lab") if k.startswith("atlas_label") else None
        if lu:
            xs = [v.co for v in me.vertices]; x0, x1 = min(v.x for v in xs), max(v.x for v in xs); y0, y1 = min(v.y for v in xs), max(v.y for v in xs)
            for l in me.loops: c = me.vertices[l.vertex_index].co; lu.data[l.index].uv = ((c.x - x0) / (x1 - x0), (c.y - y0) / (y1 - y0))
        parts.append(o)
def ops_join(L, name):
    for o in L: o.data.set_sharp_from_angle(angle=math.radians(o["ang"]))
    bpy.ops.object.select_all(action='DESELECT')
    for o in L: o.select_set(True)
    bpy.context.view_layer.objects.active = L[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = name; return o
A = ops_join(parts, "atlas"); me = A.data
if "atlas" not in me.uv_layers: me.uv_layers.new(name="atlas")
me.uv_layers["atlas"].active_render = True; me.uv_layers.active = me.uv_layers["atlas"]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0, area_weight=0, scale_to_bounds=False)
bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=2.5 / RES); bpy.ops.object.mode_set(mode='OBJECT')
print("граней атласа", len(me.polygons), "слотов", [m.name for m in me.materials], flush=True)
# остальное — в сцене при запекании: затеняет корпус
S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = 24; S.render.bake.margin = 6; S.render.bake.use_selected_to_active = False
wl = bpy.data.objects.new("wall", bpy.data.meshes.new("wall")); wl.data.from_pydata([(-2, -2, 0), (2, -2, 0), (2, 2, 0), (-2, 2, 0)], [], [(0, 1, 2, 3)]); S.collection.objects.link(wl)
def bake(kind, name, non):
    im = bpy.data.images.new(name, RES, RES, float_buffer=True, is_data=True)
    for m, d in MS.values():
        nt = d["nt"]; n = nt.nodes.get("BK") or nt.nodes.new("ShaderNodeTexImage"); n.name = "BK"; n.image = im; 
        for q in nt.nodes: q.select = False
        n.select = True; nt.nodes.active = n
        if kind == 'NORMAL': nt.links.new(d["bs"].outputs[0], d["out"].inputs[0])
        else: nt.links.new(d["em"].outputs[0], d["out"].inputs[0]); nt.links.new(d[non], d["em"].inputs[0])
    bpy.ops.object.select_all(action='DESELECT'); A.select_set(True); bpy.context.view_layer.objects.active = A; bpy.ops.object.bake(type=kind); a = np.zeros(RES * RES * 4, 'f4'); im.pixels.foreach_get(a); return a.reshape(RES, RES, 4)[::-1, :, :3]
import cv2
c = bake('EMIT', 'c', 'col'); srgb = np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 1e-6, 1) ** (1 / 2.4) - .055); cv2.imwrite(OUT + "/ac_outdoor_a.png", (np.clip(srgb, 0, 1)[:, :, ::-1] * 255 + .5).astype('u1')); print("цвет", c.mean((0, 1)).round(3), flush=True)
r = bake('EMIT', 'r', 'rough'); cv2.imwrite(OUT + "/ac_outdoor_r.png", (np.clip(r[:, :, 0], 0, 1) * 255 + .5).astype('u1')); print("шероховатость", r.mean().round(3), flush=True)
S.cycles.samples = 12; n = bake('NORMAL', 'n', None); cv2.imwrite(OUT + "/ac_outdoor_n.png", (np.clip(n, 0, 1)[:, :, ::-1] * 255 + .5).astype('u1')); print("нормаль", n.mean((0, 1)).round(3), flush=True)
# ---------- выгрузка ----------
def tri(o, uv=False, uvf=None): V, N, U, F = arrays(o, uv, uvf); return V, N, U, F
me.uv_layers.active = me.uv_layers["atlas"]; i0 = me.uv_layers.find("atlas")
if i0 != 0:
    q = np.zeros(len(me.loops) * 2, 'f4'); me.uv_layers["atlas"].data.foreach_get("uv", q); me.uv_layers[0].data.foreach_set("uv", q)
V, N, U, F = tri(A, True); G = [("ac_atlas", V, N, U, None, F)]; tot = len(F)
for k, L in OB.items():
    if k in AT or k in ("x", "fan") or not L: continue
    o = ops_join(L, k) if len(L) > 1 else L[0]; o.data.set_sharp_from_angle(angle=math.radians(40))
    f = (lambda V, N: np.column_stack([np.where(np.abs(N[:, 0]) > .7, V[:, 2], V[:, 0]), V[:, 1]])) if k == "fins" else None
    V, N, U, F = tri(o, False, f); G.append(("ac_" + k, V, N, U, None, F)); tot += len(F); print(k, len(F))
for i, (k, L) in enumerate(LB.items()):
    f = lambda V, N: np.column_stack([(V[:, 0] - V[:, 0].min()) / np.ptp(V[:, 0]), 1 - (V[:, 1] - V[:, 1].min()) / np.ptp(V[:, 1])])
    V, N, U, F = tri(L[0], False, f); G.append(("ac_label%d" % (i + 1), V, N, U, None, F))
o = ops_join(OB["fan"], "fan"); o.data.set_sharp_from_angle(angle=math.radians(40)); V, N, U, F = tri(o); V[:, 2] += 0
print("граней всего", tot, "+ крыльчатка", len(F)); glbw.write(OUT + "/ac_outdoor.glb", {"body": G, "fan": [("ac_fan", V, N, U, None, F)]})
