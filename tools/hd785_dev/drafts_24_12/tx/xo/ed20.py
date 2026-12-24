import re
def sub(p, prs):
    t=open(p).read()
    for a,b in prs:
        assert t.count(a)==1,(p,t.count(a),a[:70]); t=t.replace(a,b)
    open(p,"w").write(t)
B="tools/blender/"
t=open(B+"hd785_frame_dims.py").read()
assert "PED_PAD" not in t
t=t.rstrip("\n")+"""

# ---- площадка пьедестала радиатора и планка под лапу облицовки: рис. 184 вид A (k 303 пкс/м), [М82] PDF 82 (600 dpi, 1,413 мм/пкс), рис. 659; docs/measure/frame_audit.md
PED_SHEET_Y = 1.345                          # общий верх листа и бампера
PED_PAD = dict(x=0.945, z=4.585, w=0.118, l=0.184, c=0.022, top=1.378, r=0.0325, px=0.032, pz=0.0705)       # площадка: центр, ширина, длина, фаска, верх, центральное отверстие; 4 M16 на ±px / ±pz
GUARD_STRIP = dict(x=(1.0065, 1.0635), z=(4.655, 4.860), top=1.357, hx=1.0330, hz=(4.680, 4.835))         # планка 57 × 205 с 2 M16: место ±25 мм вдоль машины — ОЦЕНКА (рис. 184 даёт z 4,709, рис. 659 — 4,655…4,684)
"""
open(B+"hd785_frame_dims.py","w").write(t)
sub(B+"hd785_frame_v3.py",[
 ("def tower(right): return grid(tower_fn(right), (_sb[\"xb\"] - 0.012, 0.79, 1.74), (1.57, 3.15, 3.24), 0.009)",
  '''def tower(right):
    """Башня: шаг 5 мм, вершины сажаются на поле, лишние грани сливаются (≤ 0,05 мм). До 24.12.2026 — 9 мм без посадки: основания бобышек были рваными."""
    f = tower_fn(right); e = 3.71e-5; X, F = SD.cast_np(lambda P: f(np.asarray(P, float) / 1e3) * 1e3, (_sb["xb"] - 0.012 - e, 0.79 - e, 1.74 - e), (1.57, 3.15, 3.24), 0.005 * COARSE, log="башня %s" % "LR"[right])
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in X.tolist()]
    for a, b, c in F.tolist(): bm.faces.new((vs[a], vs[b], vs[c]))
    bm.normal_update(); assert bm.calc_volume(signed=True) > 0, "башня вывернута"
    return bm'''),
 ("    b = _base(); x0, x1, y0, y1, z0, z1 = D.RAIL_F_XO - 0.002, D.POST_XI + 0.002, 1.270, 1.378, 4.42, D.BUMPER_ZM; W = D.WALL\n    b._prism_xz(bm, [(sx * x0, z0), (sx * x1, z0), (sx * x1, z1), (sx * x0, z1)][::sx], y1 - W, y1, [b._circ(sx * p, q, 0.0072, 16)[::-1] for p, q in b.PED_HOLES])\n",
  '''    """Короб между лонжероном и стойкой; на его верхнем листе, вровень с бампером, — площадка пьедестала (4 M16, выемка по центру) и планка под лапу облицовки (2 M16), рис. 184 вид A.
    До 24.12.2026 был один лист на y 1,378 до самого бампера: боковина облицовки входила в него на 8,6 мм."""
    b = _base(); x0, x1, y0, y1, z0, z1 = D.RAIL_F_XO - 0.002, D.POST_XI + 0.002, 1.270, D.PED_SHEET_Y, 4.42, D.BUMPER_ZM; W = D.WALL; P, G = D.PED_PAD, D.GUARD_STRIP
    hole = lambda x, z, r=0.0072, n=16: b._circ(sx * x, z, r, n)[::-1]
    b._prism_xz(bm, [(sx * x0, z0), (sx * x1, z0), (sx * x1, z1), (sx * x0, z1)][::sx], y1 - W, y1, [hole(G["hx"], G["hz"][0])])
    u, v, c = P["w"] / 2, P["l"] / 2, P["c"]; pad = [(P["x"] + p, P["z"] + q) for p, q in ((-u, c - v), (c - u, -v), (u - c, -v), (u, c - v), (u, v - c), (u - c, v), (c - u, v), (-u, v - c))]
    b._prism_xz(bm, [(sx * p, q) for p, q in pad][::sx], y1 - 0.0004, P["top"], [hole(P["x"] + i * P["px"], P["z"] + j * P["pz"]) for i in (-1, 1) for j in (-1, 1)] + [hole(P["x"], P["z"], P["r"], 40)])
    (g0, g1), (h0, h1) = G["x"], G["z"]; st = [(g0, h0), (g1, h0), (g1, h1), (g0, h1)]
    b._prism_xz(bm, [(sx * p, q) for p, q in st][::sx], y1 - 0.0004, G["top"], [hole(G["hx"], q) for q in G["hz"]])
    for ring, leg in ((pad, 0.006), (st, 0.005)): bead(bm, [Vector((sx * p, y1, q)) for p, q in ring + ring[:1]], leg)
'''),
])
sub(B+"hd785_exterior.py",[
 ("foot = [circ(top(z), s * 1.058, 0.0072, 14) for s in (-1, 1) for z in (4.895, 4.935)]",
  "foot = [circ(top(DM.GUARD_STRIP[\"hz\"][1]), s * DM.GUARD_STRIP[\"hx\"], 0.0072, 14) for s in (-1, 1)]"),
 ("    import hd785_frame as F\n    t = 0.012; zm = F.BUMPER_ZM + t if zm is None else zm;","    import hd785_frame as F, hd785_frame_dims as DM\n    t = 0.012; zm = F.BUMPER_ZM + t if zm is None else zm;"),
])
sub(B+"hd785_frame.py",[("PED_HOLES = [(x_, z_) for x_ in (0.905, 0.985) for z_ in (4.510, 4.660)]","PED_HOLES = [(x_, z_) for x_ in (0.913, 0.977) for z_ in (4.5145, 4.6555)]")])
sub(B+"hd785_radiator.py",[
 ("base = [(0.885, 4.435), (0.900, 4.420), (0.990, 4.420), (1.005, 4.435), (1.005, 4.595), (0.990, 4.610), (0.900, 4.610), (0.885, 4.595)]",
  "base = [(0.886, 4.445), (0.908, 4.423), (0.982, 4.423), (1.004, 4.445), (1.004, 4.585), (0.982, 4.607), (0.908, 4.607), (0.886, 4.585)]     # 118 × 184, фаски 22: [М82] 83 × 130 пкс по 1,413 мм (600 dpi), рис. 184; было 120 × 190"),
 ("        for x in (0.905, 0.985):\n            for z in (4.440, 4.590):","        for x in (0.913, 0.977):                                            # шаг 64 × 141 — [М82] и рис. 184 (отношение 2,3); было 80 × 150\n            for z in (4.4445, 4.5855):"),
 ("основание 120 × 190 на площадке","основание 118 × 184 на площадке"),
])
sub(B+"hd785_cowl.py",[
 ("FOOT_X, FOOT_Z = 1.058, (4.895, 4.935)                               # отверстия лап в бампере (hd785_frame.GUARD_FOOT_HOLES)",
  "FOOT_X, FOOT_Z, FOOT_BX, FOOT_BZ = FD.GUARD_STRIP[\"hx\"], FD.GUARD_STRIP[\"hz\"], FD.GUARD_STRIP[\"x\"], FD.GUARD_STRIP[\"z\"]     # лапа и прокладки 16 — по планке рамы (рис. 184 вид A, рис. 659); было x 1,058, z 4,895 / 4,935 на бампере, без источника"),
 ("import hd785_fastener as FST  # noqa: E402\n","import hd785_fastener as FST  # noqa: E402\nimport hd785_frame_dims as FD  # noqa: E402\n"),
 ("rect(*sorted((s * 0.985, s * 1.075)), 0, 0) if False else [(min(s * 0.985, s * 1.074), 4.868), (max(s * 0.985, s * 1.074), 4.868), (max(s * 0.985, s * 1.074), 4.952 if s < 0 else 4.952), (min(s * 0.985, s * 1.074), 4.952)][:4],",
  "[(p, q) for a, b_ in [sorted((s * FOOT_BX[0], s * (XO - TG + 0.0004)))] for p, q in ((a, FOOT_BZ[0]), (b_, FOOT_BZ[0]), (b_, FOOT_BZ[1]), (a, FOOT_BZ[1]))],"),
 ("[(min(s * 0.990, s * 1.074), 4.870), (max(s * 0.990, s * 1.074), 4.870), (max(s * 0.990, s * 1.074), 4.950), (min(s * 0.990, s * 1.074), 4.950)]",
  "[(p, q) for a, b_ in [sorted((s * FOOT_BX[0], s * FOOT_BX[1]))] for p, q in ((a, FOOT_BZ[0]), (b_, FOOT_BZ[0]), (b_, FOOT_BZ[1]), (a, FOOT_BZ[1]))]"),
])
