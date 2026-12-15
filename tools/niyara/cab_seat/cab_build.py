"""Отдельная сборка кабины HD785-7 по каталогу (как в hd785.py: build_cab_body, build_cab_dash, build_cab_controls, fit)."""
import sys, os, time
sys.path.insert(0, '/home/user/my-project/tools/blender')
import bpy
t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
from mlib import *
M = std_mats()
C = collection("chassis")
import hd785_cab_body as HCB, hd785_cab_dash as HCD, hd785_cab_controls as HCC, hd785_cab_fit as HCF
HCB.build_cab_body(C, M); HCD.build_cab_dash(C, M); HCC.build_cab_controls(C, M); HCF.fit(C, M)
print('объектов', len(C.all_objects), 'за %.1f с' % (time.time() - t0))
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1])
