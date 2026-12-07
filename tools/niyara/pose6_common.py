"""Общие множества вершин и замеры для поз Нияры (используется pose_shoulderstand.py)."""
import bpy, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work")
import pose6_fk as PF, reomlib as RL
class Body:
    def __init__(self, o):
        me = o.data; self.o = o; self.me = me; self.co = np.array([v.co[:] for v in me.vertices]); self.nrm = np.array([v.normal[:] for v in me.vertices]); self.rig = rig = PF.Rig(self.co); W = rig.Wd; ix = rig.idx; co = self.co
        self.polys = [tuple(p.vertices) for p in me.polygons]; self.pmat = np.array([p.material_index for p in me.polygons]); J = rig.J
        ws = lambda pref: sum(W[:, ix[n]] for n in rig.names if n.startswith(pref))
        self.w_head = W[:, ix["spine.006"]]; self.w_arm = ws(("upper_arm", "forearm", "hand", "f_", "thumb")); self.w_leg = ws(("thigh", "shin", "foot", "toe")); self.w_hand = ws(("hand", "f_", "thumb")); self.w_uarm = ws(("upper_arm",)); self.w_fore = ws(("forearm",))
        self.w_sh = ws(("shoulder",)); z_nb = J["spine.003_tail"][2]
        self.head = self.w_head > 0.6; self.trunk = (self.w_arm < 0.5) & (self.w_head < 0.4) & (self.w_leg < 0.5)
        self.back = self.trunk & (co[:, 2] < z_nb + 0.005)                 # туловище ниже основания шеи (плечи, спина, грудь)
        self.neck = self.trunk & ~self.back
        raw = RL.weights(); wc = np.zeros(len(co))
        for nm, (vi, ww) in raw.items():
            if nm.startswith(("DEF-chin", "DEF-jaw")): np.add.at(wc, vi, ww)
        zc = co[wc > 0.5][:, 2].min(); self.chin = (wc > 0.5) & (co[:, 2] < zc + 0.03) & (co[:, 1] < co[wc > 0.5][:, 1].min() + 0.04)      # подбородок: нижняя передняя часть челюсти
        self.chest_polys = [p for p in self.polys if all(self.back[v] for v in p)]; self.trunk_polys = [p for p in self.polys if all(self.trunk[v] for v in p)]
        self.skin_polys = [p for p, m in zip(self.polys, self.pmat) if m >= 3]
    def gap(self, P, pts, polys):
        """Минимальное знаковое расстояние точек P[pts] до поверхности из polys (плюс — снаружи)."""
        bv = BVHTree.FromPolygons(P.tolist(), polys); dm = 1e9
        for i in np.nonzero(pts)[0] if pts.dtype == bool else pts:
            l, nr, _, d = bv.find_nearest(Vector(P[i])); dm = min(dm, (Vector(P[i]) - l).dot(nr))
        return dm
