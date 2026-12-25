# treelod.py <скан> <выход> <масштаб> — три уровня подробности дерева: листва прорежена частями (каждая часть — лист), ветви и ствол упрощены
import bpy, numpy as np, sys, os, time
sys.path.insert(0, os.environ['S'] + '/ph'); from tree import *; import glbw
n, out, scl = sys.argv[1], sys.argv[2], float(sys.argv[3]); P = load(n); rng = np.random.default_rng(7); t0 = time.time()
def dec(v, n_, uv, f, ratio):
    if ratio >= 1.0: return v, n_, uv, f
    me = bpy.data.meshes.new('m'); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype('f4').ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel().astype('i4')); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, 'i4')); me.update(); me.validate()
    l = me.uv_layers.new(name='uv'); l.data.foreach_set('uv', uv[f.ravel()].astype('f4').ravel()); at = me.attributes.new('nn', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', n_.astype('f4').ravel())
    ob = bpy.data.objects.new('m', me); bpy.context.collection.objects.link(ob); md = ob.modifiers.new('d', 'DECIMATE'); md.ratio = ratio; md.use_collapse_triangulate = True; e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); m.calc_loop_triangles()
    nl = len(m.loops); vi = np.empty(nl, 'i4'); m.loops.foreach_get('vertex_index', vi); u = np.empty(nl * 2, 'f4'); m.uv_layers[0].data.foreach_get('uv', u); co = np.empty(len(m.vertices) * 3, 'f4'); m.vertices.foreach_get('co', co); nn = np.empty(len(m.vertices) * 3, 'f4'); m.attributes['nn'].data.foreach_get('vector', nn); lt = np.empty(len(m.loop_triangles) * 3, 'i4'); m.loop_triangles.foreach_get('loops', lt)
    key = np.column_stack([vi, np.round(u.reshape(-1, 2) * 4096)]).astype(np.int64); _, ix, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); r = co.reshape(-1, 3)[vi[ix]], nn.reshape(-1, 3)[vi[ix]], u.reshape(-1, 2)[ix], inv.reshape(-1)[lt].reshape(-1, 3)
    e.to_mesh_clear(); bpy.data.objects.remove(ob); bpy.data.meshes.remove(me); return r
def sub(p, keep, grow):      # часть листьев, оставшиеся крупнее — крона не редеет
    w = weld(p); c = comps(w[p['f']], w.max() + 1); vc = c[w]; nc = c.max() + 1; k = rng.random(nc) < keep; cnt = np.bincount(vc, minlength=nc)[:, None]; ce = np.stack([np.bincount(vc, p['v'][:, i], nc) for i in range(3)], 1) / np.maximum(cnt, 1); v = ce[vc] + (p['v'] - ce[vc]) * grow
    mk = k[vc[p['f'][:, 0]]]; f = p['f'][mk]; u, inv = np.unique(f, return_inverse=True); return v[u], p['n'][u], p['uv'][u], inv.reshape(-1, 3), rng.random(nc)[vc[u]]
L = [p for p in P if 'leaves' in p['mat']][0]; allv = L['v']; lo, hi = allv.min(0), allv.max(0); cen = (lo + hi) / 2; cen[1] = lo[1] + (hi[1] - lo[1]) * .42; ext = (hi - lo) / 2; H = hi[1]
from scipy.spatial import cKDTree
g = np.random.default_rng(1).choice(len(allv), 60000); T = cKDTree(allv[g]); rad = ext.mean() * .22; base = np.percentile(T.query_ball_point(allv[g[:3000]], rad, return_length=True), 92)
out_m = {}
for lod, (keep, grow, tl, tb, tt) in enumerate(eval(sys.argv[4])):
    pr = []
    for p in P:
        leaf = 'leaves' in p['mat']; br = 'branches' in p['mat']
        if leaf: v, nn, uv, f, _ = sub(p, keep, grow); tgt = tl
        elif br: v, nn, uv, f, _ = sub(p, min(1, keep * 1.6), 1.0); tgt = tb
        else: v, nn, uv, f = p['v'], p['n'], p['uv'], p['f']; tgt = tt
        v, nn, uv, f = dec(v, nn, uv, f, min(1.0, tgt / len(f))); nn = nn / np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-6)
        dens = T.query_ball_point(v, rad, return_length=True) / base; d = (v - cen) / ext; r = np.linalg.norm(d, axis=1); ao = np.clip(1.15 - .75 * np.clip(dens, 0, 1) * np.clip(1.25 - r, 0, 1) - .25 * np.clip(-d[:, 1], 0, 1), .28, 1)
        if leaf: o = d / np.maximum(r, 1e-3)[:, None]; o[:, 1] += .25; nn = nn * .55 + o * .75; nn /= np.linalg.norm(nn, axis=1, keepdims=True)
        c = comps(f, len(v)); rnd = rng.random(c.max() + 1)[c]; sway = np.clip(v[:, 1] / H, 0, 1) ** 1.6 * (.35 + .65 * np.clip(r, 0, 1) if (leaf or br) else 1.0)
        col = np.column_stack([rnd, sway, ao, np.ones(len(v))]) * 255; pr.append(('leaf' if leaf else 'branch' if br else 'trunk', v * scl, nn, uv, col.round(), f)); print(lod, pr[-1][0], len(f), 'тр', flush=True)
    out_m[f'lod{lod}'] = pr
glbw.write(f'{O}{out}.glb', out_m); print(out, os.path.getsize(f'{O}{out}.glb') // 1024, 'КБ', round(time.time() - t0), 'с; высота', round(H * scl, 2))
