import sys, json, numpy as np
sys.path.insert(0, '/home/user/my-project/tools/blender')
import heads2 as H
d = json.load(open(sys.argv[1]))
def mm(v): return v * 1000.0
for pid in ('head_b', 'head_a'):
    F = H.Face(pid, d[pid], d['_tess'], d['_oval']); P = F.P
    X, Y, Z = P[:, 0], P[:, 1], P[:, 2]
    st = (Z[13] + Z[14]) / 2
    front_up = Y[61] * 0.5 + Y[291] * 0.5 - Y[0]          # насколько верхняя губа впереди уголков (−Y — к зрителю)
    low_i = min((15, 16, 17, 14), key=lambda i: Y[i]); front_lo = (Y[61] + Y[291]) / 2 - Y[low_i]
    print('%s: ширина рта %.1f мм | кайма верх %.1f, низ %.1f мм | уголки отн. смыкания: Л %+.1f, П %+.1f мм' % (pid, mm(abs(X[291] - X[61])), mm(Z[0] - Z[13]), mm(Z[14] - Z[17]), mm(Z[61] - st), mm(Z[291] - st)))
    print('    выступ вперёд от уголков: верхняя губа %.1f мм, нижняя (т.%d) %.1f мм | бороздка под губой (т.18) за нижней губой на %.1f мм | подбородок (152) за нижней губой %.1f мм' % (
        mm(front_up), low_i, mm(front_lo), mm(Y[18] - Y[low_i]), mm(Y[152] - Y[low_i])))
    print('    центр рта (смыкание) Z %.1f мм, Y %.1f мм; от носа (т.2) до верхней губы %.1f мм' % (mm(st), mm((Y[13] + Y[14]) / 2), mm(Z[2] - Z[0])))
