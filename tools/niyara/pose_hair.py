"""Волосы Нияры по силе тяжести для любой ориентации головы.
Оболочка причёски — решётка «азимут × высота» (NT столбцов × NR рядов): каждый столбец — прядь от макушки вниз.
Ряды, лежащие на черепе (в исходной форме ближе ATT мм к коже головы и выше линии ушей), жёстко следуют за головой;
свободная часть — цепочки постоянной длины (PBD): сила тяжести по мировой −Z, сохранение длин вдоль пряди, слабая связь
с соседними прядями (оболочка остаётся поверхностью), убывающая от корня жёсткость формы, столкновения с телом/одеждой
и с опорой (коврик, пол). Библиотека: settle(...); запуск отдельно:
    python pose_hair.py -- src.blend dst.blend head.json      (head.json: {"R": 3×3, "t": [x,y,z], "zmat": 0.006, "mat": [x0,x1,y0,y1]})
"""
import bpy, sys, json, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
NT, NR, NL = 192, 102, 6; NZ = NR - NL
def read_grid(me):
    """Номера вершин сетки по развёртке: G[ряд, столбец] (верхний ряд слит в полюс — номера повторяются)."""
    uv = np.array([d.uv[:] for d in me.uv_layers[0].data]); lv = np.array([l.vertex_index for l in me.loops])
    gi = np.rint((1 - uv[:, 1]) * (NR - 1)).astype(int); gj = np.rint(uv[:, 0] * NT).astype(int) % NT; G = np.full((NR, NT), -1); G[gi, gj] = lv; return G
def settle(V0, R_h, t_h, rest_head_bvh, z_ear, coll_bvh, coll_off, zplane, steps=360, ATT=0.010, S0=0.45, LAM=0.022, press=None, center=None, log=print):
    """V0 [NR,NT,3] — исходная форма (голова прямо). Голова в позе: p → R_h @ p + t_h.
    rest_head_bvh — кожа головы в исходной стойке; coll_bvh — поверхности в позе, coll_off[номер грани] — отступ волос от неё, м;
    zplane(x, y) → высота опоры (коврик/пол). Возвращает V [NR,NT,3] и словарь контроля."""
    R_h = np.asarray(R_h, float); t_h = np.asarray(t_h, float); X0 = V0[:NZ].copy(); Xr = X0 @ R_h.T + t_h
    d0 = np.zeros((NZ, NT)); Xc = X0.copy(); cen = Vector(center) if center is not None else None
    for i in range(NZ):
        for j in range(NT):
            p = Vector(X0[i, j]); l, n, _, d = rest_head_bvh.find_nearest(p); d0[i, j] = (p - l).dot(n) if l is not None else 1.0
            if press is None or l is None or d0[i, j] <= press: continue
            q = l + n * press                                   # волосы, лежащие на голове: вплотную к коже (лёжа объём причёски примят)
            if cen is not None:                                 # по лучу от центра головы — без изломов сетки
                dr = (p - cen).normalized(); h = rest_head_bvh.ray_cast(cen + dr * 0.35, -dr, 0.35)
                if h[0] is not None and (p - h[0]).dot(dr) > 0: q = h[0] + dr * min((p - h[0]).dot(dr), press * 1.3)
            Xc[i, j] = np.array(q)
    if press is not None:
        for it in range(2): Xc[1:-1] = 0.5 * Xc[1:-1] + 0.125 * (Xc[:-2] + Xc[2:] + np.roll(Xc[1:-1], 1, 1) + np.roll(Xc[1:-1], -1, 1))
    if press is None: att = (d0 < ATT) & (X0[:, :, 2] > z_ear)
    else:                                                      # вся волосистая часть выше линии ушей — «корни»: следует за головой, не ниже опоры
        att = (X0[:, :, 2] > z_ear) & (d0 < 0.06); Xa = Xc @ R_h.T + t_h; Xa[:, :, 2] = np.maximum(Xa[:, :, 2], zplane(Xa[:, :, 0], Xa[:, :, 1]) + 0.0012); Xr = np.where(att[:, :, None], Xa, Xr)
    att[:6] = True; att = np.logical_and.accumulate(att, axis=0)        # прикреплённая часть — сплошная от макушки
    L = np.linalg.norm(X0[1:] - X0[:-1], axis=2); w0 = np.linalg.norm(np.roll(X0, -1, 1) - X0, axis=2)
    ell = np.cumsum(np.where(att[1:], 0.0, L), axis=0); ell = np.vstack([np.zeros((1, NT)), ell]); stiff = np.where(att, 1.0, S0 * np.exp(-ell / LAM))[:, :, None]
    free = ~att; fi, fj = np.nonzero(free); X = Xr.copy(); Xp = X.copy(); g = np.array([0.0, 0.0, -9.81]); dt = 1.0 / 60.0; DAMP = 0.45
    log("волосы: прикреплено к голове %d точек из %d (%.0f %%), свободных %d; длина свободной части прядей: от %.0f до %.0f мм" % (att.sum(), att.size, 100 * att.mean(), free.sum(), ell[-1].min() * 1e3, ell[-1].max() * 1e3))
    def lengths():
        for i in range(1, NZ):
            d = X[i] - X[i - 1]; n = np.maximum(np.linalg.norm(d, axis=1), 1e-9); f = free[i]; X[i][f] = (X[i - 1] + d * (L[i - 1] / n)[:, None])[f]
    def lateral():
        d = np.roll(X, -1, 1) - X; n = np.maximum(np.linalg.norm(d, axis=2), 1e-9); tg = np.clip(n, 0.55 * w0, 1.3 * w0); c = (0.25 * (n - tg) / n)[:, :, None] * d
        X[...] = np.where(free[:, :, None], X + c - np.roll(c, 1, 1), X)
    def collide(final=False):
        nb = 0; dmin = 1e9; contact = np.zeros((NZ, NT), bool)
        for i, j in zip(fi, fj):
            p = Vector(X[i, j]); l, n, idx, d = coll_bvh.find_nearest(p, 0.04)
            if l is None: continue
            sd = (p - l).dot(n); off = coll_off[idx]
            if final: dmin = min(dmin, sd); nb += sd < 0
            elif sd < off:
                q = l + n * off; zp = float(zplane(q.x, q.y)) + 0.0015
                if q.z < zp:                                  # тело прижато к опоре: прядь выходит из-под него вбок, а не вниз
                    nh = Vector((n.x, n.y, 0.0)); ln = nh.length
                    if ln > 0.05: q = p + nh / ln * min((off - sd) / max(ln, 0.25), 0.01)
                    q.z = zp
                X[i, j] = np.array(q); contact[i, j] = True
        return nb, dmin, contact
    def plane():
        zp = zplane(X[:, :, 0], X[:, :, 1]) + 0.0015; low = free & (X[:, :, 2] < zp); X[:, :, 2] = np.where(low, zp, X[:, :, 2]); return low
    for st in range(steps):                                    # квазистатическая укладка: сильное затухание, без раскачивания
        v = np.clip((X - Xp) * (1 - DAMP), -0.004, 0.004); Xp = X.copy(); X = np.where(free[:, :, None], X + v + g * dt * dt, Xr)
        X = np.where(free[:, :, None], X + stiff * (Xr - X), Xr)
        for k in range(3): lengths(); lateral(); onp = plane()
        _, _, con = collide(); lengths(); onp = plane() | onp
        fr = (onp | con)[:, :, None]; X = np.where(fr & free[:, :, None], Xp + (X - Xp) * 0.35, X); lengths(); plane()         # трение на опоре и на теле
        if st % 60 == 59 or st == steps - 1: log("   шаг %d: наибольшее смещение за шаг %.2f мм, на опоре %d точек" % (st + 1, np.linalg.norm(X - Xp, axis=2).max() * 1e3, int(onp.sum())))
    for k in range(6): lengths(); collide(); plane()
    # точки, оставшиеся зажатыми между телом и опорой: подтягиваются к предыдущей точке своей пряди (прядь там заканчивается под телом)
    for it in range(3):
        nfix = 0
        for i, j in zip(fi, fj):
            p = Vector(X[i, j]); l, n, idx, d = coll_bvh.find_nearest(p, 0.04)
            if l is not None and (p - l).dot(n) < 0.0003: X[i, j] = X[i - 1, j]; nfix += 1
        if nfix == 0: break
    nb, dmin, _ = collide(final=True); zp = zplane(X[:, :, 0], X[:, :, 1]); below = int((free & (X[:, :, 2] < zp - 1e-6)).sum()); stretch = np.linalg.norm(X[1:] - X[:-1], axis=2) / np.maximum(L, 1e-9)
    V = np.zeros((NR, NT, 3)); V[:NZ] = X
    d = X[NZ - 1] - X[NZ - 2]; d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    for k in range(NL):                                        # подворот среза: короткая складка у края, не ниже опоры
        V[NZ + k] = X[NZ - 1] - d * (0.0015 * (k + 1)) + np.array([0, 0, 0.0004 * (k + 1)]); V[NZ + k][:, 2] = np.maximum(V[NZ + k][:, 2], zplane(V[NZ + k][:, 0], V[NZ + k][:, 1]) + 0.0015)
    lf = free[1:]; info = dict(stretch_q=[float(q) for q in np.percentile(stretch[lf], [1, 50, 99])], n_stretched=int((stretch[lf] > 1.1).sum()), n_links=int(lf.sum()), under_body=int(nb), min_gap_body_mm=float(dmin * 1e3), under_plane=below, min_gap_plane_mm=float((X[:, :, 2] - zp)[free].min() * 1e3), stretch_max=float(stretch[free[1:]].max()), stretch_min=float(stretch[free[1:]].min()), attached=int(att.sum()))
    return V, info
if __name__ == "__main__":
    S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); a = sys.argv[sys.argv.index("--") + 1:]; H = json.load(open(a[2]))
    raise SystemExit("Отдельный запуск: используйте pose_shoulderstand.py как образец сборки сцены (нужны исходная стойка и поверхности позы)")

# ======================================================================================================================
# settle2: прядевая модель «корни — свободная длина» (жёстко только полоса у корней; волосы над кожей головы держатся
# корнями под ними с ограниченной слабиной; всё, что за пределами волосистой части, — свободные пряди)
# ======================================================================================================================
def alpha_grid(me, img):
    """Непрозрачность текстуры в каждой точке решётки (максимум по окрестности ячейки)."""
    TW, TH = img.size; A = np.array(img.pixels[:], np.float32).reshape(TH, TW, 4)[..., 3]
    from scipy import ndimage as ndi
    Am = ndi.maximum_filter(A, size=(max(3, TH // (NR - 1)), max(3, TW // NT)))
    i = np.arange(NR)[:, None]; j = np.arange(NT)[None, :]; v = 1 - i / (NR - 1); u = j / NT
    y = np.clip((v * TH).astype(int), 0, TH - 1); x = np.clip((u * TW).astype(int), 0, TW - 1); return Am[y, x], A
def settle2(V0, R_h, t_h, scalp_fn, head_bvh0, coll_bvh, coll_off, zplane, opaque, steps=500, ROOT=0.015, TETHER=0.008, S0=0.06, LAM=0.015, head_c=None, face_fn=None, log=print):
    """V0 [NR,NT,3] — исходная форма (голова прямо, мировые координаты исходной стойки); голова в позе: p → R_h @ p + t_h.
    scalp_fn(точка кожи) → True, если это волосистая часть головы; head_bvh0 — кожа головы в исходной стойке;
    coll_bvh/coll_off — поверхности в позе и отступы; zplane(x, y) — высота опоры; opaque [NR,NT] — непрозрачность текстуры."""
    R_h = np.asarray(R_h, float); t_h = np.asarray(t_h, float); X0 = V0[:NZ].copy(); Xr = X0 @ R_h.T + t_h; op = opaque[:NZ] > 0.3
    d0 = np.zeros((NZ, NT)); sc = np.zeros((NZ, NT), bool); fc = np.zeros((NZ, NT), bool); nrm_r = np.zeros((NZ, NT, 3)); skin_r = np.zeros((NZ, NT, 3))
    for i in range(NZ):
        for j in range(NT):
            p = Vector(X0[i, j]); l, n, _, d = head_bvh0.find_nearest(p); d0[i, j] = (p - l).dot(n); sc[i, j] = d0[i, j] < 0.03 and scalp_fn(np.array(l)); nrm_r[i, j] = n; skin_r[i, j] = l
            if face_fn is not None: fc[i, j] = d0[i, j] < 0.03 and face_fn(np.array(l))
    L = np.linalg.norm(X0[1:] - X0[:-1], axis=2); arc = np.vstack([np.zeros((1, NT)), np.cumsum(L, axis=0)])
    # граница волосистой части по каждой пряди — сглажена по соседним прядям (без «ступенек» между прядями)
    r_end = np.array([int(np.argmin(sc[:, j])) if not sc[:, j].all() else NZ for j in range(NT)], float)
    from scipy import ndimage as ndi
    r_end = ndi.median_filter(r_end, size=7, mode="wrap"); r_end = ndi.uniform_filter1d(r_end, 5, mode="wrap"); r_endf = r_end.copy(); r_end = np.round(r_end).astype(int)
    to_face = np.array([fc[min(max(r_end[j], 0), NZ - 1):min(r_end[j] + 4, NZ), j].any() for j in range(NT)])          # прядь выходит с волосистой части на лицо (линия роста спереди)
    to_face = ndi.binary_closing(np.r_[to_face, to_face, to_face], iterations=2)[NT:2 * NT]
    rows = np.arange(NZ)[:, None]; on = rows < r_end[None, :]
    rig = on & (arc <= ROOT); rig[:2] = True                 # полоса у корней (макушка, пробор): жёстко с головой
    teth = on & ~rig                                         # над волосистой частью: корни под прядью держат её в пределах слабины
    free = ~rig
    slack = TETHER * np.clip((arc - ROOT) / 0.02, 0.0, 1.0)  # слабина растёт от корней
    # отступ от кожи головы для волос над волосистой частью: объём нижних слоёв (сжимается у опоры)
    base_off = 0.002 + 0.6 * np.maximum(d0 - 0.002, 0.0)
    # длина от ближайшей жёсткой/привязанной точки вниз по пряди: убывающая память формы (малая изгибная жёсткость)
    anch = rig | teth; ell = np.zeros((NZ, NT)); 
    for i in range(1, NZ): ell[i] = np.where(anch[i], 0.0, ell[i - 1] + L[i - 1])
    stiff = np.where(rig, 1.0, np.where(teth, 0.25, S0 * np.exp(-ell / LAM)))[:, :, None]
    lat_ok = (op & np.roll(op, -1, 1)) | (teth & np.roll(teth, -1, 1))       # связь с соседней прядью — между непрозрачными точками и по слою на голове
    w0 = np.linalg.norm(np.roll(X0, -1, 1) - X0, axis=2)
    log("граница волосистой части по прядям (ряд): от %d до %d; " % (r_end.min(), r_end.max()) + "волосы: жёстко у корней %d точек (%.1f %%), над волосистой частью на корнях (слабина %.0f мм) %d (%.1f %%), свободных прядей %d (%.1f %%)" % (rig.sum(), 100 * rig.mean(), TETHER * 1e3, teth.sum(), 100 * teth.mean(), (free & ~teth).sum(), 100 * (free & ~teth).mean()))
    X = Xr.copy()
    # пряди надо лбом и висками: начальное положение — откинуты назад от линии роста и лежат поверх волос (дальше решает физика)
    nfold = 0
    for j in np.nonzero(to_face)[0]:
        rf = float(r_endf[j]); a_hl = float(np.interp(rf, np.arange(NZ), arc[:, j])); i0 = int(math.ceil(rf))
        for i in range(i0, NZ):
            a_ = arc[i, j] - a_hl; s_ = max(a_hl - a_, 0.02); r_ = np.interp(s_, arc[:, j], np.arange(NZ)); i1 = int(min(r_, NZ - 2)); t_ = r_ - i1
            base = Xr[i1, j] * (1 - t_) + Xr[i1 + 1, j] * t_; nb = (nrm_r[i1, j] * (1 - t_) + nrm_r[i1 + 1, j] * t_) @ R_h.T; nb /= max(np.linalg.norm(nb), 1e-9)
            X[i, j] = base + nb * (0.0022 * min(a_ / 0.004, 1.0)); nfold += 1
    log("пряди надо лбом и висками откинуты назад от линии роста: прядей %d, точек %d" % (int(to_face.sum()), nfold))
    Xp = X.copy(); g = np.array([0.0, 0.0, -9.81]); dt = 1.0 / 60.0; DAMP = 0.35; fi, fj = np.nonzero(free)
    sk_r = skin_r @ R_h.T + t_h; nr_r = nrm_r @ R_h.T
    def lengths():                                           # «следование за ведущим»: вниз по пряди длины звеньев сохраняются
        for i in range(1, NZ):
            d = X[i] - X[i - 1]; n_ = np.maximum(np.linalg.norm(d, axis=1), 1e-9); f = free[i]; X[i][f] = (X[i - 1] + d * (L[i - 1] / n_)[:, None])[f]
    def lateral():
        d = np.roll(X, -1, 1) - X; n_ = np.maximum(np.linalg.norm(d, axis=2), 1e-9); tg = np.clip(n_, 0.7 * w0, 1.3 * w0); c = (0.35 * lat_ok * (n_ - tg) / n_)[:, :, None] * d
        X[...] = np.where(free[:, :, None], X + c - np.roll(c, 1, 1), X)
    def tether():                                            # привязка корнями: не дальше TETHER от своего места на голове и не глубже объёма нижних слоёв
        dv = X - Xr; dn = np.linalg.norm(dv, axis=2); k = teth & (dn > slack); X[k] = Xr[k] + dv[k] * (slack[k] / np.maximum(dn[k], 1e-9))[:, None]
        h = ((X - sk_r) * nr_r).sum(2); zrel = Xr[:, :, 2] - zplane(Xr[:, :, 0], Xr[:, :, 1]); off = 0.002 + (base_off - 0.002) * np.clip((zrel - 0.008) / 0.015, 0, 1)
        k2 = teth & (h < off); X[k2] = X[k2] + nr_r[k2] * (off[k2] - h[k2])[:, None]
    def collide(final=False):
        nb = 0; dmin = 1e9; contact = np.zeros((NZ, NT), bool)
        for i, j in zip(fi, fj):
            p = Vector(X[i, j]); l, n, idx, d = coll_bvh.find_nearest(p, 0.04)
            if l is None: continue
            sd = (p - l).dot(n); off = coll_off[idx]
            if final: dmin = min(dmin, sd); nb += sd < 0; continue
            if sd < off:
                q = l + n * off; zp = float(zplane(q.x, q.y)) + 0.0015
                if q.z < zp:
                    nh = Vector((n.x, n.y, 0.0)); ln = nh.length
                    if ln > 0.05: q = p + nh / ln * min((off - sd) / max(ln, 0.25), 0.01)
                    q.z = zp
                X[i, j] = np.array(q); contact[i, j] = True
        return nb, dmin, contact
    def plane():
        zp = zplane(X[:, :, 0], X[:, :, 1]) + 0.0015; low = free & (X[:, :, 2] < zp); X[:, :, 2] = np.where(low, zp, X[:, :, 2]); return low
    hc_ = np.asarray(head_c if head_c is not None else Xr[rig].mean(0), float); fo = np.nonzero((free & ~teth & op).ravel())[0]
    quads = [(i * NT + j, i * NT + (j + 1) % NT, (i + 1) * NT + (j + 1) % NT, (i + 1) * NT + j) for i in range(NZ - 1) for j in range(NT) if on[i, j] and on[i + 1, j] and on[i, (j + 1) % NT] and on[i + 1, (j + 1) % NT]]
    layer = [None]
    def hair_layer(rebuild=False):                           # волосы на волосах: свободные непрозрачные пряди не проходят под слой волос на голове
        if rebuild or layer[0] is None: layer[0] = BVHTree.FromPolygons(X.reshape(-1, 3).tolist(), quads)
        bv = layer[0]; Xf = X.reshape(-1, 3); n_ = 0
        for k in fo:
            p = Vector(Xf[k]); l, nr, _, d = bv.find_nearest(p, 0.02)
            if l is None: continue
            no = nr if (np.array(l) - hc_) @ np.array(nr) > 0 else -nr; sd = (p - l).dot(no)
            if sd < 0.0015 and (p - l).length < 0.02: Xf[k] = np.array(l + no * 0.0015); n_ += 1
        return n_
    for st in range(steps):
        v = np.clip((X - Xp) * (1 - DAMP), -0.004, 0.004); Xp = X.copy(); X = np.where(free[:, :, None], X + v + g * dt * dt, Xr)
        X = np.where(free[:, :, None], X + stiff * 0.05 * (Xr - X), Xr)               # слабая память формы
        for k in range(3): lengths(); tether(); lateral(); onp = plane()
        _, _, con = collide(); hair_layer(st % 20 == 0); lengths(); tether(); onp = plane() | onp
        fr = onp[:, :, None]; X = np.where(fr & free[:, :, None], Xp + (X - Xp) * 0.3, X); lengths(); plane()      # трение — на опоре
        if st % 100 == 99 or st == steps - 1: mv_ = np.linalg.norm(X - Xp, axis=2); log("   шаг %d: наибольшее смещение за шаг: непрозрачные пряди %.2f мм (99%% %.2f), все %.2f мм; на опоре %d точек" % (st + 1, mv_[op].max() * 1e3, np.percentile(mv_[op], 99) * 1e3, mv_.max() * 1e3, int(onp.sum())))
    for k in range(6): lengths(); tether(); collide(); hair_layer(True); plane()
    for it in range(3):                                      # зажатые между телом и опорой точки — к предыдущей точке пряди
        nfix = 0
        for i, j in zip(fi, fj):
            p = Vector(X[i, j]); l, n, idx, d = coll_bvh.find_nearest(p, 0.04)
            if l is not None and (p - l).dot(n) < 0.0003: X[i, j] = X[i - 1, j]; nfix += 1
        if nfix == 0: break
    nb, dmin, _ = collide(final=True); zp = zplane(X[:, :, 0], X[:, :, 1]); below = int((free & (X[:, :, 2] < zp - 1e-6)).sum()); stretch = np.linalg.norm(X[1:] - X[:-1], axis=2) / np.maximum(L, 1e-9)
    V = np.zeros((NR, NT, 3)); V[:NZ] = X; d = X[NZ - 1] - X[NZ - 2]; d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    for k in range(NL): V[NZ + k] = X[NZ - 1] - d * (0.0015 * (k + 1)) + np.array([0, 0, 0.0004 * (k + 1)]); V[NZ + k][:, 2] = np.maximum(V[NZ + k][:, 2], zplane(V[NZ + k][:, 0], V[NZ + k][:, 1]) + 0.0015)
    lf = free[1:]
    return V, dict(stretch_q=[float(q) for q in np.percentile(stretch[lf], [1, 50, 99])], stretch_max=float(stretch[lf].max()), n_stretched=int((stretch[lf] > 1.1).sum()), n_links=int(lf.sum()), under_body=int(nb), min_gap_body_mm=float(dmin * 1e3), under_plane=below, min_gap_plane_mm=float((X[:, :, 2] - zp)[free].min() * 1e3), rig=rig, teth=teth, scalp=sc)

# ======================================================================================================================
# settle3: построение без «кусков» (квазистатическая висящая прядь). Корни 1–1,5 см прилегают к коже; волосы на верхней
# (опорной) стороне головы лежат как уложены; там, где голова уже не держит прядь (бок), прядь сходит с головы, падает
# к опоре с ограниченным изгибом и ложится на коврик веером. Длины звеньев сохраняются точно; соседние пряди сглаживаются.
# ======================================================================================================================
def settle3(V0, R_h, t_h, scalp_fn, face_fn, head_bvh0, coll_bvh, coll_off, zplane, opaque, head_c, ROOT=0.015, ZS=0.30, ZLOW=0.025, TURN=0.035, NSM=12, FOLD=True, log=print):
    from scipy import ndimage as ndi
    R_h = np.asarray(R_h, float); t_h = np.asarray(t_h, float); X0 = V0[:NZ].copy(); Xr = X0 @ R_h.T + t_h; op = opaque[:NZ] > 0.3; hc = np.asarray(head_c, float)
    d0 = np.zeros((NZ, NT)); sc = np.zeros((NZ, NT), bool); fc = np.zeros((NZ, NT), bool); nrm = np.zeros((NZ, NT, 3)); skn = np.zeros((NZ, NT, 3))
    for i in range(NZ):
        for j in range(NT):
            p = Vector(X0[i, j]); l, n, _, d = head_bvh0.find_nearest(p); d0[i, j] = (p - l).dot(n); nrm[i, j] = n; skn[i, j] = l
            sc[i, j] = d0[i, j] < 0.03 and scalp_fn(np.array(l)); fc[i, j] = d0[i, j] < 0.03 and face_fn(np.array(l))
    np_ = nrm @ R_h.T; sp_ = skn @ R_h.T + t_h; L = np.linalg.norm(X0[1:] - X0[:-1], axis=2); arc = np.vstack([np.zeros((1, NT)), np.cumsum(L, axis=0)])
    r_end = np.array([int(np.argmin(sc[:, j])) if not sc[:, j].all() else NZ for j in range(NT)], float)
    r_end = ndi.uniform_filter1d(ndi.median_filter(r_end, size=7, mode="wrap"), 5, mode="wrap"); r_endf = r_end.copy(); r_end = np.round(r_end).astype(int)
    to_face = np.array([fc[min(max(r_end[j], 0), NZ - 1):min(r_end[j] + 4, NZ), j].any() for j in range(NT)]); to_face = ndi.binary_closing(np.r_[to_face, to_face, to_face], iterations=2)[NT:2 * NT]
    zmat = lambda P: zplane(P[..., 0], P[..., 1])
    X = Xr.copy()
    # (1) корни: первые ROOT по длине пряди — вплотную к коже (2,5 мм); дальше по волосистой части — уложенный объём, сжатый к коже
    root = arc <= ROOT; off = np.where(root, 0.0025, np.clip(0.6 * d0, 0.0025, 0.008)); onsc = np.arange(NZ)[:, None] < r_end[None, :]
    lay = onsc | root; X = np.where(lay[:, :, None], sp_ + np_ * off[:, :, None], X)
    # волосы над волосистой частью лежат на голове; сход с головы — там, где кончается волосистая часть (ниже ушей, на шее)
    k_d = np.maximum(r_end, int(np.argmax(arc[:, 0] > ROOT)) + 1).astype(int)
    # между головой и опорой волосы не уходят ни в опору, ни в голову
    zp0 = zmat(X) + 0.0015; lowz = lay & (X[:, :, 2] < zp0); X[:, :, 2] = np.where(lowz, zp0, X[:, :, 2])
    # (2) пряди надо лбом и висками: откинуты назад от линии роста и лежат поверх волос
    nfold = 0
    if FOLD:
        for j in np.nonzero(to_face)[0]:
            rf = float(r_endf[j]); a_hl = float(np.interp(rf, np.arange(NZ), arc[:, j])); i0 = int(math.ceil(rf))
            for i in range(i0, NZ):
                a_ = arc[i, j] - a_hl; s_ = max(a_hl - a_, ROOT + 0.005); r_ = np.interp(s_, arc[:, j], np.arange(NZ)); i1 = int(min(r_, NZ - 2)); t_ = r_ - i1
                base = X[i1, j] * (1 - t_) + X[i1 + 1, j] * t_; nb = np_[i1, j] * (1 - t_) + np_[i1 + 1, j] * t_; nb /= max(np.linalg.norm(nb), 1e-9)
                X[i, j] = base + nb * (0.0022 * min(a_ / 0.004, 1.0)); nfold += 1
            k_d[j] = NZ
    free = np.arange(NZ)[:, None] >= k_d[None, :]
    def march(j):
        i0 = k_d[j]
        if i0 >= NZ: return
        p = X[i0 - 1, j].copy(); d = X[i0 - 1, j] - X[i0 - 2, j]; d /= max(np.linalg.norm(d), 1e-9)
        for i in range(i0, NZ):
            Li = L[i - 1, j]; onm = p[2] <= float(zplane(p[0], p[1])) + 0.0017
            if onm:
                gh = np.array([d[0], d[1], 0.0]); rad = p - hc; rad[2] = 0; rad /= max(np.linalg.norm(rad), 1e-9)
                gh = gh / max(np.linalg.norm(gh), 1e-9) if np.linalg.norm(gh) > 0.2 else rad; tgt = 0.6 * gh + 0.4 * rad; tgt /= np.linalg.norm(tgt)
            else: tgt = np.array([0.0, 0.0, -1.0])
            ang = math.acos(max(-1.0, min(1.0, float(d @ tgt)))); mx = TURN * Li * 1e3
            if ang > 1e-6:
                ax = np.cross(d, tgt); na = np.linalg.norm(ax)
                if na < 1e-9: ax = np.cross(d, [1.0, 0, 0]); na = np.linalg.norm(ax)
                ax /= na; th = min(ang, mx); d = d * math.cos(th) + np.cross(ax, d) * math.sin(th) + ax * (ax @ d) * (1 - math.cos(th))
            q = p + d * Li
            for _ in range(3):
                r = coll_bvh.find_nearest(Vector(q), 0.03)
                if r[0] is not None:
                    sd = (Vector(q) - r[0]).dot(r[1]); o_ = coll_off[r[2]]
                    if sd < o_: q = np.array(r[0] + r[1] * o_)
                zp = float(zplane(q[0], q[1])) + 0.0015
                if q[2] < zp: q[2] = zp
                v = q - p; q = p + v / max(np.linalg.norm(v), 1e-9) * Li
            zp = float(zplane(q[0], q[1])) + 0.0015
            if q[2] < zp: q[2] = zp
            d = (q - p) / max(np.linalg.norm(q - p), 1e-9); p = q; X[i, j] = q
    for j in range(NT): march(j)
    def ftl():
        for i in range(1, NZ):
            f = free[i]
            if not f.any(): continue
            v = X[i] - X[i - 1]; n_ = np.maximum(np.linalg.norm(v, axis=1), 1e-9); X[i][f] = (X[i - 1] + v * (L[i - 1] / n_)[:, None])[f]
    def collide_all():
        nfix = 0
        for i, j in zip(*np.nonzero(free)):
            r = coll_bvh.find_nearest(Vector(X[i, j]), 0.03)
            if r[0] is not None:
                sd = (Vector(X[i, j]) - r[0]).dot(r[1]); o_ = coll_off[r[2]]
                if sd < o_: X[i, j] = np.array(r[0] + r[1] * o_); nfix += 1
        zp = zmat(X) + 0.0015; low = free & (X[:, :, 2] < zp); X[:, :, 2] = np.where(low, zp, X[:, :, 2]); return nfix
    # (3) сглаживание поперёк прядей (соседние пряди — гладкой полосой), длины звеньев — точно
    fl = free & np.roll(free, 1, 1) & np.roll(free, -1, 1)
    for it in range(NSM):
        Xs = 0.5 * X + 0.25 * (np.roll(X, 1, 1) + np.roll(X, -1, 1)); X[fl] = Xs[fl]; ftl(); collide_all(); ftl()
    for it in range(2): collide_all(); ftl()
    # зажатые между телом и опорой точки — к предыдущей точке пряди
    for it in range(3):
        nf = 0
        for i, j in zip(*np.nonzero(free)):
            r = coll_bvh.find_nearest(Vector(X[i, j]), 0.03)
            if r[0] is not None and (Vector(X[i, j]) - r[0]).dot(r[1]) < 0.0003: X[i, j] = X[i - 1, j]; nf += 1
        if nf == 0: break
    nb = 0; dmin = 1e9
    for i, j in zip(*np.nonzero(free)):
        r = coll_bvh.find_nearest(Vector(X[i, j]), 0.03)
        if r[0] is not None: sd = (Vector(X[i, j]) - r[0]).dot(r[1]); dmin = min(dmin, sd); nb += sd < 0
    zp = zmat(X); below = int((X[:, :, 2] < zp - 1e-6).sum()); stretch = np.linalg.norm(X[1:] - X[:-1], axis=2) / np.maximum(L, 1e-9)
    V = np.zeros((NR, NT, 3)); V[:NZ] = X; d = X[NZ - 1] - X[NZ - 2]; d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    for k in range(NL): V[NZ + k] = X[NZ - 1] + d * (0.0004 * (k + 1)) - np.array([0, 0, 0.0002 * (k + 1)]); V[NZ + k][:, 2] = np.maximum(V[NZ + k][:, 2], zmat(V[NZ + k]) + 0.0012)
    log("волосы: корни (%.0f мм) прилегают к коже; уложены на голове %d точек; откинуты назад надо лбом %d прядей (%d точек); сходят с головы и падают %d прядей (%d точек)" % (ROOT * 1e3, int((~free).sum()), int(to_face.sum()), nfold, int((k_d < NZ).sum()), int(free.sum())))
    return V, dict(stretch_q=[float(q) for q in np.percentile(stretch, [1, 50, 99])], stretch_max=float(stretch.max()), n_stretched=int((stretch > 1.05).sum()), n_links=int(stretch.size), under_body=int(nb), min_gap_body_mm=float(dmin * 1e3) if nb >= 0 else 0.0, under_plane=below, min_gap_plane_mm=float((X[:, :, 2] - zp).min() * 1e3), free=free, k_d=k_d, to_face=to_face, r_end=r_end)
