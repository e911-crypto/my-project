import re
def sub(f,prs):
    s=open(f).read()
    for a,b in prs:
        assert s.count(a)==1,(f,s.count(a),a[:70]); s=s.replace(a,b)
    open(f,"w").write(s); print(f,len(prs))
F="tools/blender/hd785_hyd_accum.py"
sub(F,[
('YAW = math.radians(20.5)','YAW = math.radians(21.3)'),
('ORG = {1: (1.0525, 2.6225), -1: (1.0615, 2.6197)}   # передняя кромка наружной грани листа на машине: (|x|, z)',
 'ORG = {1: (1.0765, 2.6465), -1: (1.0855, 2.6437)}   # передняя кромка наружной грани листа на машине: (|x|, z). Рис. 414 / 419 + 24 мм по лучу (|x|, z, y), которого на них не видно: виды P и Z стр. 165\nDY = 0.014                                          # то же по высоте: все y таблицы → машина'),
('b = FD.ACC_BOSSES[sx]; return [("up", FD.ACC_X[0], b[0][0], (b[0][1], b[1][1])), ("lo", FD.ACC_X[1], b[2][0], (b[2][1], b[3][1])), ("rear", FD.ACC_X[2], b[4][0], tuple(q[1] for q in b[4:7]))]',
 'b = [(z, y - DY, r) for z, y, r in FD.ACC_BOSSES[sx]]; return [("up", FD.ACC_X[0], b[0][0], (b[0][1], b[1][1])), ("lo", FD.ACC_X[1], b[2][0], (b[2][1], b[3][1])), ("rear", FD.ACC_X[2], b[4][0], tuple(q[1] for q in b[4:7]))]'),
('V((sx * ex, -ez, 0))) @ Matrix.Rotation(f, 4, "Z")','V((sx * ex, -ez, DY))) @ Matrix.Rotation(f, 4, "Z")'),
('+ V((sx * ex, 0, ez))]','+ V((sx * ex, DY, ez))]'),
('(sy(y1), U_ST, 0.025)','(sy(y1), U_ST, 0.050)'),
('(sw(0.002), -0.226, 0.010), (sw(0.010), -0.262, 0.012), (sw(0.024), -0.303, 0.015), (sw(0.048), -0.331, 0.015),','(sw(0.003), -0.2225, 0.006), (sw(0.0395), -0.3165, 0.020), (sw(0.064), -0.337, 0.020),   # внутренняя кромка — прямая вдоль стенки башни (вид P стр. 165)\n            '),
])
sub("tools/blender/hd785_frame_dims.py",[
('TOWER_XO = 1.030                         # наружная стенка. [190] (было 1,012)',
 'TOWER_XO = 1.012                         # наружная стенка верхней отливки. [208] план: линии 1,005…1,018 при z 2,25…2,57, ±6 мм. 1,030 (22.12) — ошибка: это торцы приливов и линия касания скругления корня консоли на [190]\nTOWER_XO_LOW = (1.000, 2.330, 2.420)     # та же стенка у пояса: |x|, y низа и верха перехода. Пояс 0,9985…1,003 [190]; кромка плиты 561-43-8B910 прямая вдоль стенки (стр. 165, вид P). ОЦЕНКА ±6 мм'),
])
sub("tools/blender/hd785_frame_v3.py",[
('x - D.TOWER_XO, 0.025); f = SD.smax(f, -neck(D.TOWER_XO + 0.015, 0.072), 0.008)',
 'x - (XL0 + (D.TOWER_XO - XL0) * step((y - YL0) / (YL1 - YL0))), 0.025); f = SD.smax(f, -neck(XL0 + 0.015, 0.042), 0.008)'),
('ya, yb = D.TOWER_SEAM; F0, F1, F2 = D.TOWER_FRONT','ya, yb = D.TOWER_SEAM; F0, F1, F2 = D.TOWER_FRONT; XL0, YL0, YL1 = D.TOWER_XO_LOW'),
])
sub("tools/hd785_dev/frame/deviations.py",[("'[190] 1,030; [208] 1,012',1.030,20)","'[208] 1,012',1.012,10)")])
