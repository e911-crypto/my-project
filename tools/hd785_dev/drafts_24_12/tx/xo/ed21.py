def sub(p, prs):
    t=open(p).read()
    for a,b in prs:
        assert t.count(a)==1,(p,t.count(a),a[:80]); t=t.replace(a,b)
    open(p,"w").write(t)
B="tools/blender/"
sub(B+"hd785_frame_dims.py",[
 ("z=(4.655, 4.860), top=1.357, hx=1.0330, hz=(4.680, 4.835))         # планка 57 × 205 с 2 M16: место ±25 мм вдоль машины — ОЦЕНКА (рис. 184 даёт z 4,709, рис. 659 — 4,655…4,684)",
  "z=(4.655, 4.860), top=1.365, hx=1.0330, hz=(4.680, 4.835))         # планка 57 × 205 × 20 с 2 M16: z 4,655…4,862 по рис. 515 (202 пкс/м, от площадки пьедестала) и рис. 659; рис. 184 даёт z 4,709 (вид A нарисован не в сборе); ребро планки на рис. 184 — 22 мм, на рис. 515 — 27 мм при площадке 33 / 38"),
])
sub(B+"hd785_cowl.py",[
 ("Y0, YC, YT = 1.3632, 3.250, 3.395 ","Y0, YC, YT = FD.GUARD_STRIP[\"top\"] + 0.0062, 3.250, 3.395 "),
 ("        pts = [(s * XO, ZR), (s * XO, ZC), (s * XC, ZF), (s * 0.925, ZF)]; P = path2(pts, 0.012, 4); S = P[-1][0]\n",
  "        q = 0.0 if s > 0 else TG; e = q * math.tan(math.pi / 8)          # толщина листа ложится влево от пути: у правого борта путь — по внутренней грани (до 24.12.2026 правая боковина и стойка стояли на 3,5 мм снаружи)\n"
  "        pts = [(s * (XO - q), ZR), (s * (XO - q), ZC - e), (s * (XC - e), ZF - q), (s * 0.925, ZF - q)]; P = path2(pts, 0.012, 4); S = P[-1][0]\n"),
])
sub(B+"hd785_radiator.py",[
 ("    for f in bm.faces[nf:]:\n        f.material_index = 1\n    for x, y in rivets:",
  "    rub = list(bm.faces)[nf:]\n    for f in rub:\n        f.material_index = 1\n    _lip(bm, rub, s)\n    for x, y in rivets:"),
 ("def _baffle(coll, M, pn, s, steel, rubber, rivets, legs=(), zl=4.563):",
  '''def _lip(bm, rub, s):
    """Кромка резины шире облицовки (свободный край 1,099 по [М82], боковина изнутри 1,0765): за краем листа она отогнута дугой постоянной длины вперёд и ложится
    на боковину. Сторона отгиба — ОЦЕНКА (резина стоит перед листом). До 24.12.2026 резина проходила сквозь боковину на 19 мм."""
    L, D, z0 = XBO - XBS, X_SEAL - XBS, ZBF0 + TB; lo, hi = 0.05, math.pi
    for _ in range(60):                                                 # sin θ / θ = D / L
        th = 0.5 * (lo + hi); lo, hi = (th, hi) if math.sin(th) / th > D / L else (lo, th)
    Rb = L / th; n = 12; geo = set(rub)
    for k in range(n):
        g = [f for f in geo if f.is_valid]; r = bmesh.ops.bisect_plane(bm, geom=g + list({e for f in g for e in f.edges}) + list({v for f in g for v in f.verts}), dist=1e-7,
                                                                      plane_co=_bl((s * (XBS + L * k / n), 0, 0)), plane_no=_bl((1, 0, 0)))
        geo = {e for e in r["geom"] if isinstance(e, bmesh.types.BMFace)}
    for v in {v for f in geo if f.is_valid for v in f.verts}:
        a = s * v.co.x - XBS
        if a <= 1e-7:
            continue
        t = -v.co.y - z0; q = a / Rb
        v.co = _bl((s * (XBS + (Rb - t) * math.sin(q)), v.co.z, z0 + Rb - (Rb - t) * math.cos(q)))


def _baffle(coll, M, pn, s, steel, rubber, rivets, legs=(), zl=4.563):'''),
 ("XBS, XBO, YBO1, YBO0 = 1.015, 1.099, 3.166, 1.172 ","X_SEAL, YBS0 = 1.0760, 1.221                  # боковина облицовки изнутри (1,0765) без 0,5 мм; низ стального листа щитков 13 / 19 — на 49 мм выше резины (рис. 185: 12 пкс при 243 пкс/м)\nXBS, XBO, YBO1, YBO0 = 1.015, 1.099, 3.166, 1.172 "),
 ("st = [[(XW, 1.255), (0.900, 1.245), (0.900, YBO0), (XBS, YBO0), (XBS, 1.778), (XW, 1.778)]]","st = [[(XW, 1.255), (0.900, 1.245), (0.900, YBS0), (XBS, YBS0), (XBS, 1.778), (XW, 1.778)]]"),
 ("riv(XR, 1.20, 1.66, 6)","riv(XR, 1.211, 1.785, 7)     # 7 заклёпок через 82 мм — рис. 185"),
])
