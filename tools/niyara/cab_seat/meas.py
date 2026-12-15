# замеры тела в покое: ладонь (толщина до кожи у линии хвата), пальцы (радиус), стопа/ботинок (подошва), спина, ягодицы
import bpy, numpy as np, json
bpy.ops.wm.open_mainfile(filepath='/tmp/claude-0/s/980377828174/scratchpad/ny/ny_rig.blend', load_ui=False)
ny = bpy.data.objects['ny']; body = bpy.data.objects['head']
V = np.array([v.co[:] for v in body.data.vertices]); names = [g.name for g in body.vertex_groups]
W = np.zeros((len(V), len(names)))
for v in body.data.vertices:
    for g in v.groups: W[v.index, g.group] = g.weight
dom = W.argmax(1); gi = {n: i for i, n in enumerate(names)}
R = {}
for s, sg in (('L', 1), ('R', -1)):
    hb = ny.data.bones['DEF-hand.' + s]; M = np.array(hb.matrix_local); h0 = M[:3, 3]; d0 = M[:3, 1]
    t = ny.data.bones['DEF-f_index.01.' + s]; Mt = np.array(t.matrix_local)
    # ладонная сторона: куда сгибаются пальцы (локальная +z пальца), ортогонализовать к d0
    p0 = Mt[:3, 2] - d0 * (Mt[:3, 2] @ d0); p0 /= np.linalg.norm(p0)
    r0 = np.cross(p0, d0); th = np.array(ny.data.bones['DEF-thumb.01.' + s].head_local) - h0
    if r0 @ th < 0: r0 = -r0
    hand = np.isin(dom, [gi[n] for n in names if n in ('DEF-hand.' + s,) or n.startswith('DEF-palm') and n.endswith(s)])
    P = V[hand] - h0; cd, cp, cr = P @ d0, P @ p0, P @ r0
    prof = []
    for a in np.arange(0.02, 0.09, 0.01):
        m = (cd > a - 0.005) & (cd < a + 0.005) & (np.abs(cr) < 0.02)
        if m.sum(): prof.append((round(a, 3), round(cp[m].max(), 4), round(cp[m].min(), 4), round(cr[(cd > a - 0.005) & (cd < a + 0.005)].min(), 4), round(cr[(cd > a - 0.005) & (cd < a + 0.005)].max(), 4)))
    print(s, 'd0', d0.round(3), 'p0', p0.round(3), 'r0', r0.round(3))
    print(' ладонь: дист, ладонная кожа, тыльная, радиальн. min/max', prof)
    fr = {}
    for f in ('index', 'middle', 'ring', 'pinky', 'thumb'):
        for k in ('01', '02', '03'):
            n = 'DEF-%s.%s.%s' % ('thumb' if f == 'thumb' else 'f_' + f, k, s)
            if n not in gi: continue
            b = ny.data.bones[n]; Mb = np.array(b.matrix_local); hb_ = Mb[:3, 3]; y = Mb[:3, 1]; z = Mb[:3, 2]; x = Mb[:3, 0]
            m = dom == gi[n]; Q = V[m] - hb_; ax = Q @ y; perp = Q - ax[:, None] * y; rr = np.linalg.norm(perp, axis=1)
            pz = Q @ z
            fr[n] = (int(m.sum()), round(b.length, 4), round(float(np.percentile(rr, 50)), 4), round(float(pz.max()), 4), round(float(-pz.min()), 4), round(float(np.abs(Q @ x).max()), 4))
    for n, v in fr.items(): print('  %-18s n %5d len %.4f r50 %.4f ладон %.4f тыл %.4f бок %.4f' % ((n,) + v))
    R[s] = {'d0': d0.tolist(), 'p0': p0.tolist(), 'r0': r0.tolist(), 'prof': prof, 'fing': fr}
json.dump(R, open('/tmp/claude-0/s/980377828174/scratchpad/ny/meas.json', 'w'))
# ботинок: подошва
for s in ('L', 'R'):
    fb = ny.data.bones['DEF-foot.' + s]; a = np.array(fb.head_local)
    so = bpy.data.objects['g_boot_sole_' + s]; Vs = np.array([v.co[:] for v in so.data.vertices]) @ np.array(so.matrix_world)[:3, :3].T + np.array(so.matrix_world)[:3, 3]
    up = bpy.data.objects['g_boot_upper_' + s]; Vu = np.array([v.co[:] for v in up.data.vertices]) @ np.array(up.matrix_world)[:3, :3].T + np.array(up.matrix_world)[:3, 3]
    allb = np.vstack([Vs, Vu])
    print('ботинок', s, 'лодыжка', a.round(4), 'подошва z', Vs[:, 2].min().round(4), Vs[:, 2].max().round(4), 'пятка y', allb[:, 1].max().round(4), 'носок y', allb[:, 1].min().round(4), 'x', allb[:, 0].min().round(3), allb[:, 0].max().round(3))
    bot = Vs[Vs[:, 2] < Vs[:, 2].min() + 0.002]
    print('   нижние точки подошвы: y от', bot[:, 1].min().round(4), 'до', bot[:, 1].max().round(4), ' n', len(bot))
