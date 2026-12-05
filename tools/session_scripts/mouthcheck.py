import sys, json, numpy as np
sys.path.insert(0, '/home/user/my-project/tools/blender')
import heads2 as H
d = json.load(open(sys.argv[1]))
for flag in (False, True):
    H.PEOPLE['head_a']['mouth_sym'] = flag
    F = H.Face('head_a', d['head_a'], d['_tess'], d['_oval']); P = F.P
    X, Y, Z = P[:, 0], P[:, 1], P[:, 2]; st = (Z[13] + Z[14]) / 2
    print('выровнено' if flag else 'как было ', '| уголки по высоте: Л %+.1f, П %+.1f мм (разница %.1f) | наклон линии губ %.1f°' % (
        (Z[61] - st) * 1000, (Z[291] - st) * 1000, abs(Z[61] - Z[291]) * 1000, np.degrees(np.arctan2(Z[291] - Z[61], X[291] - X[61]))))
