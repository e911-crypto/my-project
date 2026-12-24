def sub(p,prs):
    s=open(p).read()
    for a,b in prs:
        assert s.count(a)==1,(p,s.count(a),a[:70]); s=s.replace(a,b)
    open(p,"w").write(s)
sub("tools/blender/hd785_cowl.py",[
("по двум рисункам они перекрылись бы на 14…23 мм (точность каждого ±15) — кромка на косом участке взята на 8…25 мм впереди чтения, просвет до ноги 7…11 мм — ОЦЕНКА",
 "по двум рисункам они перекрылись бы на 8 мм (z 4,409 против передней грани ноги 4,417 у y 3,12; точность каждого чтения ±15) — кромка на косом участке взята на 13…18 мм впереди чтения, просвет до ноги 11 мм — ОЦЕНКА"),
("(0.014, YC + 0.012), (0.022, 3.200), (0.150, 2.780)","(0.016, YC + 0.012), (0.034, 3.200), (0.155, 2.780)")])
sub("tools/blender/hd785_steer_cyl.py",[
("""    for tb in (0.14, 0.60):                                           # порты: поршневая полость (у дна), штоковая (у головки)
        bx = box(coll, 'tmp', (0.04, 0.032, 0.04), (tb, RO - 0.004 + 0.016, 0.0), ST, bevel=0.0)
        bx.matrix_world = Rl @ bx.matrix_world
        bosses.append(bx)
    cyl = _union([barrel, eye] + bosses)
    for tb in (0.14, 0.60):
        _hole(coll, ST, cyl, Vector((tb, 0, 0)), Hd, 0.006, BORE - 0.005, RO + 0.05, 12)
""",
"""    # рис. 390 / 392: у днища — круглая бобышка с гнездом M24 × 1,5 под угольник 30; у головки — высокий блок, из него к днищу торчит наружный конец ORFS
    # под гайку трубки 28 (кольцо 2). Высота оси конца — H_TB hd785_hyd_crossover (план 9JY03222); Ø42 бобышки — рис. 390 (27 пкс при k 0,52), ±3
    import hd785_hyd_crossover as HX, hd785_hyd_lib as HL
    TB1, TB2, T_ST = 0.14, 0.60, 0.555; HB = 0.089; HT = HX.H_TB
    bosses.append(_rev(coll, 'tmp', [(0, RO - 0.004), (0.021, RO - 0.004), (0.021, HB - 0.0015), (0.0195, HB), (0, HB)], X * TB1, Hd, ST, 40))
    h2 = HT + 0.020 - (RO - 0.004); bx = box(coll, 'tmp', (0.04, h2, 0.04), (TB2, RO - 0.004 + h2 / 2, 0.0), ST, bevel=0.0)
    bx.matrix_world = Rl @ bx.matrix_world; bosses.append(bx)
    cyl = _union([barrel, eye] + bosses)
    _hole(coll, ST, cyl, X * TB1, Hd, 0.006, BORE - 0.005, HB - 0.010, 12)
    cut(cyl, _rev(coll, 'tmp_cut', [(0, HB + 0.001), (0.01375, HB + 0.001), (0.01375, HB), (0.0122, HB - 0.0024), (0.01149, HB - 0.0026), (0.01149, HB - 0.0175), (0, HB - 0.0175)], X * TB1, Hd, ST, 40))
    _hole(coll, ST, cyl, X * TB2, Hd, 0.006, BORE - 0.005, HT + 0.003, 12)
    _hole(coll, ST, cyl, X * (TB2 - 0.021) + Hd * HT, X, HL.ORFS[6][3] / 2000.0, 0.0, 0.0225, 28)
    bs = bmesh.new(); bs.from_mesh(cyl.data); HL.orfs_face(bs, Vector(B(*(X * T_ST + Hd * HT))), Vector(B(*(-X))), 6, TB2 - 0.020 + 0.0005 - T_ST - HL.ORFS[6][5] / 1000.0); bs.to_mesh(cyl.data); bs.free()
""")])
sub("tools/blender/hd785_steer_front.py",[
("; f = np.maximum(f, -np.maximum(r - 0.0043, H1 - 0.018 - h))\n    bar = _bar(P)","                    # резьбовые отверстия — вычитанием после сетки (поле с шагом 4,2 мм давало рваную стенку)\n    bar = _bar(P)"),
("    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])\n    _mk(_finish(_mesh_obj('frame_steer_cross', bm)",
"""    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    import hd785_hyd_lib as HL
    v0 = bm.calc_volume()
    for q, w in HYD_BOSS:                                  # M10 × 43 глухие, с фаской
        HL.cut(bm, [HL.lathe(bmesh.new(), Vector(B(q, Y_LINK + H1 + 0.026, w)), Vector(B(0, -1, 0)), [(0, 0), (0.0056, 0), (0.0056, 0.001), (0.0043, 0.0023), (0.0043, 0.044), (0, 0.044)], 32, False)])
    if not 3.0e-6 < v0 - bm.calc_volume() < 8.0e-6: raise ValueError('коробка рычага: отверстия М10 — объём %.6f → %.6f' % (v0, bm.calc_volume()))
    _mk(_finish(_mesh_obj('frame_steer_cross', bm)""")])
p=__import__("os").environ["R"]+"/tx/xo/xo2.py"
sub(p,[('t=col("steer_tubes"); X.build_cyl_tubes(t,M)','t=col("steer_tubes"); import hd785_steer_cyl as SC; SC.build_steer_cyl(t,M)'),("frame_b17","frame_b18"),
("bpy.ops.wm.save_as_mainfile","""import bmesh
for o in list(t.objects)+list(x.objects):
    if o.type=="MESH" and ("steer_cyl@" in o.name or "frame_steer_cross@" in o.name):
        b=bmesh.new(); b.from_mesh(o.data); print("СЕТКА",o.name[:50],"вершин",len(b.verts),"незамкнутых",sum(not e.is_manifold for e in b.edges),"объём см3 %.1f"%(b.calc_volume(signed=True)*1e6))
bpy.ops.wm.save_as_mainfile""")])
