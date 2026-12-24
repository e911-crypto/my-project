p='/home/user/my-project/tools/blender/hd785_frame_dims.py'; s=open(p).read()
def R(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:70]); s=s.replace(a,b)
R("(1.050, 2.945, 2.600))   # скошенный","(1.050, 2.937, 2.600))   # скошенный")
R("TXF_T = (0.022, 0.020)                   # толщина внутренней и наружной плит: их лица — x 0,583 и 0,808, к ним","TXF_T = (0.030, 0.020)                   # толщина внутренней и наружной плит: рис. 442 — внутренняя 32 ± 6 мм (5 точек рисунка; было 22), лица x 0,575 и 0,808, к ним")
i=s.index("WEB_HOLES = "); j=s.index("\n",i)
s=s[:j+1]+'''# резьбы под болты смежных узлов (место — по модулям этих узлов; до сборки №7 эти болты сидели в сплошном металле, qa/bolt_nohole.py)
WEB_M12 = {1: [(x, y) for x in (1.236, 1.500) for y in (1.375, 2.218)] + list(WEB_HOLES), -1: [(x, y) for x in (1.258, 1.520) for y in (1.372, 2.214, 2.811)]}   # болты крышек и трапа: рис. 461 / 470, IMG_1612 × IMG_1591
WEB_M10 = ((1.270, 2.982), (1.556, 2.982))           # L.H.: болты пластины 569-54-81391 у выреза (рис. 461)
WEB_WIN_R = (1.305, 1.445, 1.420, 1.720)             # R.H.: окно стенки под лючок крышки, x0, x1, y0, y1 (рис. 470). Было y 1,59…1,88
HEAD_M16_L = [(x, z) for x in (1.148, 1.230, 1.309) for z in (4.335, 4.513)]   # L.H., лист головы: лапа стойки капота 561-46-81681 (рис. 461, 663)
POST_M12_R = ((4.666, 1.570),)                       # R.H., наружная полка: щиток массы W3132-009001 (z, y)
TOWER_M12_R = ((1.800, 3.082),)                      # R.H., наружная стенка башни: боковина M3142-003001 (y, z)
BUMPER_M16 = [(x, 1.180) for x in (-0.160, -0.350, -0.520, -0.690, -0.800, -1.020)]   # лицо бампера: ступени J3240-006009 / 007002 (x, y)
BUMPER_M12 = [(x, z) for x in (-1.199, -1.549) for z in (4.930, 4.975)]               # низ бампера: трап J3220-101012 (x, z)
HORN_M10 = (2.230, -2.653)                           # внутренняя грань рога: скобы рукавов смазки W3122-010005 (y, z), ОЦЕНКА ±30 мм
HORN_BOSS_R = ((2.563, -2.667), (2.486, -2.609), (2.467, -2.680), (2.378, -2.704))    # R.H.: четыре прилива внутри рога (y, z), рис. 440; Ø28 × 12 и резьба М10 — ОЦЕНКА, деталь на них не опознана
SUSP_FLAG = (0.346, 0.938)                           # направление флажка верхнего пальца задней подвески (y, z): болт (2,263; −2,492) впереди пальца. Было строго вверх
'''+s[j+1:]
open(p,'w').write(s)
p='/home/user/my-project/tools/blender/hd785_frame_v3.py'; s=open(p).read()
# стойки
R("wh = [b._circ(x, Lv(y), 0.007, 16)[::-1] for x, y in D.WEB_HOLES] + ([[(1.30, 0.25), (1.30, 0.55), (1.44, 0.55), (1.44, 0.25)]] if sx < 0 else [])",
  "w0, w1, w2, w3 = D.WEB_WIN_R; wh = [b._circ(x, Lv(y), 0.0051, 16)[::-1] for x, y in D.WEB_M12[sx]] + ([[(w0, Lv(w2)), (w0, Lv(w3)), (w1, Lv(w3)), (w1, Lv(w2))]] if sx < 0 else [b._circ(x, Lv(y), 0.0042, 16)[::-1] for x, y in D.WEB_M10[:1]])")
R("[b._circ(z, y, 0.012, 16)[::-1] for z, y in list(rows) + two] + [port])\n    # передняя","[b._circ(z, y, 0.012, 16)[::-1] for z, y in list(rows) + two] + [port] + ([b._circ(z, y, 0.0051, 16)[::-1] for z, y in D.POST_M12_R] if sx < 0 else []))\n    # передняя")
R("[b._circ(x, z, 0.00875, 16)[::-1] for x, z in m20] if sx > 0 else []","[b._circ(x, z, 0.00875, 16)[::-1] for x, z in m20] + [b._circ(x, z, 0.0069, 16)[::-1] for x, z in D.HEAD_M16_L] if sx > 0 else []")
# башня R.H.
R("for y in D.EXH_BR2[2]]                      # кронштейн 2 тройника: резьба М12","for y in D.EXH_BR2[2]] + [(Vector((-0.902, y, z)), ax * -1.0, 0.0051, 0.056) for y, z in D.TOWER_M12_R]                      # кронштейн 2 тройника: резьба М12")
# хвост
R("None, [(Vector((sx * D.SUSP_BOSS_X[0], sy + 0.085, sz)), ax, 0.0060, 0.030)])","None, [(Vector((sx * D.SUSP_BOSS_X[0], sy + 0.085 * D.SUSP_FLAG[0], sz + 0.085 * D.SUSP_FLAG[1])), ax, 0.0060, 0.030), (Vector((sx * D.SUSP_BOSS_X[0], *D.HORN_M10)), ax, 0.0042, 0.032)])\n        if sx < 0:\n            for y, z in D.HORN_BOSS_R: b._tube(bm, (-D.HORN_X[0] - 0.002, y, z), (1.0, 0.0, 0.0), 0.0042, 0.014, 0.014, 24); bead(bm, [Vector((-D.HORN_X[0], y + 0.014 * math.cos(a), z + 0.014 * math.sin(a))) for a in np.linspace(0, 2 * math.pi, 17)], 0.003)")
R('ax, 0.231, (0, 1, 0), "01010-81425", 0.025)','ax, 0.231, (0, *D.SUSP_FLAG), "01010-81425", 0.025)')
# фланец R.H. и бампер
R("exhaust_post(bm); flanges(bm); arm_tabs(bm)","exhaust_post(bm); tapped(bm, flanges, ARM_TAP); arm_tabs(bm)")
R("hood_pads(bm); bumper(bm)","hood_pads(bm); tapped(bm, bumper, [((x, y, _exterior().BZ + 0.001), (0, 0, -1), 0.0069, 0.040) for x, y in D.BUMPER_M16] + [((x, _exterior().BY0 - 0.001, z), (0, 1, 0), 0.0051, 0.030) for x, z in D.BUMPER_M12])")
a=s.index("def grid(fn, lo, hi, h):")
s=s[:a]+'''ARM_TAP = [((D.FL_R_X + D.FL_T + 0.0032, y, z), (1, 0, 0), 0.0079, 0.014) for z, y in ((D.FL_ZC - 0.170, D.FL_YC + 0.185), (D.FL_ZC, D.FL_YC + 0.185), (D.FL_ZC + 0.170, D.FL_YC + 0.185), (D.FL_ZC + 0.185, D.FL_YC))]   # концы болтов М18 фланца R.H. — в листах выноса и валике за фланцем


def tapped(bm, fn, holes):
    """Сварная часть fn(…) из отдельных оболочек → bm; отверстия (точка, ось внутрь, r, глубина) — вычитанием в каждой задетой оболочке, с проверкой объёма."""
    tmp = bmesh.new(); fn(tmp); tmp.verts.ensure_lookup_table(); tmp.verts.index_update(); seen = [False] * len(tmp.verts); b = _base(); n = 0
    cut = []
    for p, a, r, L in holes: c = hole_cyl(p, a, r, L); q = np.array([v.co[:] for v in c.verts]); cut.append((c, q.min(0), q.max(0), math.pi * r * r * L, [False]))
    for v0 in tmp.verts:
        if seen[v0.index]: continue
        st = [v0]; seen[v0.index] = True; isl = []
        while st:
            a = st.pop(); isl.append(a)
            for e in a.link_edges:
                w = e.other_vert(a)
                if not seen[w.index]: seen[w.index] = True; st.append(w)
        q = np.array([v.co[:] for v in isl]); lo, hi = q.min(0), q.max(0); k = bmesh.new(); mp = {v: k.verts.new(v.co) for v in isl}
        for f in {f for v in isl for f in v.link_faces}: k.faces.new([mp[v] for v in f.verts]).smooth = f.smooth
        for c, l, h, V, hit in cut:
            if (h < lo).any() or (l > hi).any(): continue
            v_ = k.calc_volume(); SD.bool_bm(k, c); d = abs(v_) - abs(k.calc_volume())
            assert -1e-7 < d < V * 1.05, ("сверловка оболочки", fn.__name__, v_, d, V)
            if d > 1e-8: hit[0] = True; n += 1
        me = bpy.data.meshes.new("tmp"); k.to_mesh(me); k.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    print("  %s: резьб %d, оболочек просверлено %d, без металла %d" % (fn.__name__, len(cut), n, sum(1 for c in cut if not c[4][0])), flush=True)
    for c in cut: c[0].free()
    tmp.free()


'''+s[a:]
# полоса снизу внутренних плит 5 / 6
R("    z0, z1, z2, z3 = 1.412, 1.430, 1.646, 1.664; g =","    st = [(1.388, 1.387), (1.634, 1.343), (1.664, 1.343), (1.690, 1.372), (1.690, 1.392), (1.664, 1.396), (1.634, 1.396), (1.388, 1.440)]                 # накладная полоса со стороны лонжерона под его низом (рис. 442: линия на 52 мм выше кромки); толщина 8 мм — ОЦЕНКА\n    b._prism_zy(m, b._ccw(st), *sorted((s * (xf - e), s * (xf + 0.008))), [b._circ(z, y, 0.0105, 16)[::-1] for z, y in D.TXF_BOLTS[2:]])\n    z0, z1, z2, z3 = 1.412, 1.430, 1.646, 1.664; g =")
open(p,'w').write(s)
