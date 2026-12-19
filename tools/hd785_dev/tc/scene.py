import bpy, sys, math, os
from mathutils import Matrix
sys.path.insert(0, '/home/user/my-project/tools/blender')
bpy.ops.wm.open_mainfile(filepath=sys.argv[-2])
T = Matrix.Translation((0, -3.11, 1.7)) @ Matrix.Rotation(math.pi/2, 4, 'Z')
for o in bpy.data.objects:
    if o.type == 'MESH': o.matrix_world = T @ o.matrix_world
from mlib import std_mats, collection, B
M = std_mats(); C = collection("chassis")
R, FZ, RZ, FX = 1.345, 2.85, -2.10, 4.325 / 2
import hd785_frame as HF; HF.build_frame(C, M); print("OK frame", flush=True)
import hd785_mounts as HM; HM.build_engine_mounts(C, M); print("OK mounts", flush=True)
import hd785_rear_axle as HRA
b = set(C.objects); HRA.build_rear_axle(C, M)
for o in list(C.objects):
    if o not in b and o.type == "MESH": o.matrix_world = Matrix.Translation(B(0, R, RZ)) @ o.matrix_world
print("OK rear axle", flush=True)
import hd785_front_brakes as HFB
for s, fc in HFB.build_all(M).items():
    for o in list(fc.objects): o.matrix_world = Matrix.Translation(B(s * FX, R, FZ)) @ o.matrix_world
print("OK front axle hubs", flush=True)
import hd785_susp_front as HSF; HSF.build_front(C, M); print("OK front susp", flush=True)
import hd785_susp_rear as HSR; HSR.build_rear(C, M); print("OK rear susp", flush=True)
import hd785_steer_front as HST
for fn in ("build_mount_plates", "build_steer"):
    try: getattr(HST, fn)(C, M); print("OK", fn, flush=True)
    except Exception as e: print("FAIL", fn, e, flush=True)
# гидроцилиндры поворота строит hd785_steer_front.build_steer (вызов HSC.build_steer_cyl) — второй вызов давал дубли
import hd785_hoist as HH
HH.build_frame_bracket(C, M, (1.2, 0.985, -0.32)); print("OK hoist frame bracket", flush=True)
HH.build_hoist(C, M); print("OK hoist cylinders", flush=True)      # оба цилиндра подъёма кузова (без кузова верхний конец свободен)
from hd785_wheel import build_wheel
TW = 0.749; RX = (1.75 - 0.446, 1.75 + 0.446)
Wf = collection("wheel_front"); build_wheel(Wf, "front", M, R, TW)
Wo = collection("wheel_outer"); build_wheel(Wo, "rear", M, R, TW)
Wi = collection("wheel_inner"); build_wheel(Wi, "inner", M, R, TW)
W = collection("wheels")
def place(src, x, z, flip):
    for o in list(src.objects):
        d = o.copy(); d.data = o.data
        m = Matrix.Translation(B(x, R, z))
        if flip: m = m @ Matrix.Rotation(math.pi, 4, 'Z')
        d.matrix_world = m @ o.matrix_world; W.objects.link(d)
for sx in (-1, 1):
    place(Wf, sx * FX, FZ, sx < 0); place(Wi, sx * RX[0], RZ, sx < 0); place(Wo, sx * RX[1], RZ, sx < 0)
for c in (Wf, Wo, Wi):
    for o in c.objects: o.hide_render = True; o.hide_viewport = True
print("OK wheels", flush=True)
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1]); print("SAVED", flush=True)
