import json, numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial import ConvexHull
from matplotlib.path import Path as _Path
S = "/tmp/claude-0/s/704453742176/scratchpad/"
PW_, PH_ = Image.open(S + "nw/photo.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); a1, a2 = A_[:3, 0], A_[:3, 1]
s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
Xc = np.array(json.load(open(S + "reom/cam_fixed.json"))["Xc"])
def ear_points(V):
    uV = PW_ / 2 + ((V - Xc) @ rgt) * s; vV = PH_ / 2 + ((V - Xc) @ dn) * s; fV = -((V - Xc) @ fwd) * s; out = []
    for side_, sg in (("L", 1), ("R", -1)):
        Zm = np.load(S + "reom/ear_mask_%s.npz" % side_); fs, vs, rim, bgD = Zm["fs"], Zm["vs"], Zm["ear"], Zm["bg"]
        ry, rx = np.where(rim); pts = np.c_[rx, ry].astype(float); hull = ConvexHull(pts); gy, gx = np.mgrid[0:rim.shape[0], 0:rim.shape[1]]
        foot = _Path(pts[hull.vertices]).contains_points(np.c_[gx.ravel(), gy.ravel()]).reshape(rim.shape) | rim
        fi_ = np.clip(np.interp(fV, fs, np.arange(len(fs))), 0, len(fs) - 1); vi = np.clip(np.interp(vV, vs, np.arange(len(vs))), 0, len(vs) - 1)
        ing = (fV >= fs[0]) & (fV <= fs[-1]) & (vV >= vs[0]) & (vV <= vs[-1]); ft = ndi.map_coordinates(foot.astype(float), [vi, fi_], order=0); bgv = ndi.map_coordinates(bgD, [vi, fi_], order=1)
        ev = ing & (ft > 0.5) & (sg * (uV - PW_ / 2) - bgv > -8) & (sg * (uV - PW_ / 2) > 0); out.append(V[ev])
    return np.concatenate(out)
