"""Проверочные кадры полной машины из сборки full51 (шасси, кузов на оси PIV, колёса) + цилиндры подъёма как в hd785.py
(предпросмотр). VIEWS_JSON — список видов, BODYGLB — кузов."""
import sys, os, math
sys.path.insert(0, '/tmp/claude-0/s/704453742176/scratchpad/bodyfix3'); sys.path.insert(0, '/home/user/my-project/tools/blender')
import bpy
from mathutils import Matrix, Vector
import body_views as BV
D = os.environ.get('FULLDIR', '/tmp/claude-0/s/704453742176/scratchpad/full51')
def load_scene():
    parts = []
    parts += BV.place(BV.imp(D + '/hd785_chassis.glb'), Matrix.Identity(4))
    parts += BV.place(BV.imp(os.environ.get('BODYGLB', D + '/hd785_body.glb')), BV.T(BV.B(*BV.PIV)))
    for sx in ((-1, 1) if not os.environ.get('NOWHEELS') else ()):
        flip = Matrix.Rotation(math.pi, 4, 'Z') if sx < 0 else Matrix.Identity(4)
        parts += BV.place(BV.imp(D + '/hd785_wheel_front.glb'), BV.T(BV.B(sx * BV.FX, BV.R - 0.04, BV.FZ)) @ flip)
        parts += BV.place(BV.imp(D + '/hd785_wheel_inner.glb'), BV.T(BV.B(sx * BV.RX[0], BV.R - 0.04, BV.RZ)) @ flip)
        parts += BV.place(BV.imp(D + '/hd785_wheel_outer.glb'), BV.T(BV.B(sx * BV.RX[1], BV.R - 0.04, BV.RZ)) @ flip)
    if os.environ.get('HOISTGLB'):                 # цилиндры подъёма по каталогу (hd785_hoist.py), машинные координаты
        parts += BV.place(BV.imp(os.environ['HOISTGLB']), Matrix.Identity(4))
    elif os.environ.get('HOIST', '1') == '1':       # цилиндры подъёма — как hoist_cylinder() в hd785.py (радиусы по мануалу)
        import mlib
        M = mlib.std_mats(); C = mlib.collection('hoist')
        HCF, PIV = (1.2, 1.05, -0.31), (0.0, 2.709, -3.235)
        HCB = (1.035, 2.265, -0.47)
        for sx in (-1, 1):
            A, Bp = Vector((sx * HCF[0], HCF[1], HCF[2])), Vector((sx * HCB[0], HCB[1], HCB[2]))
            d = Bp - A; L = d.length; u = d / L
            for nm, r, t0, t1, m in (("hoist_barrel", 0.128, 0.0, 0.6, "yellow"), ("hoist_ring", 0.142, 0.55, 0.6, "black"),
                                     ("hoist_ring", 0.142, 0.0, 0.06, "black"), ("hoist_stage1", 0.100, 0.58, 0.82, "chrome"),
                                     ("hoist_stage2", 0.065, 0.8, 0.97, "chrome")):
                p0, p1 = A + u * (L * t0), A + u * (L * t1)
                parts.append(mlib.tube(C, nm, [tuple(p0), tuple(p1)], r, M[m], seg=24))
    print('ДЕТАЛЕЙ в сцене', len(parts), flush=True)
    return parts
BV.load_scene = load_scene
BV.main()
