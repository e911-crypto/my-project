import sys, os, collections
os.environ['NORENDER'] = '1'
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import bpy
from mlib import *
reset(); M = std_mats()
import hd785_block as HB, hd785_crank as HC, hd785_piston as HP, hd785_camshaft as HCAM, hd785_head as HH, hd785_valvetrain as HV, hd785_geartrain as HG, hd785_flywheel as HFW, hd785_housing as HHS, hd785_pan as HPN, hd785_damper as HD, hd785_frontsupport as HFS, hd785_intake as HI, hd785_exhaust as HE, hd785_turbo as HT, hd785_turbo_oil as HTO, hd785_output_damper as HOD, hd785_oilpump as HOP, hd785_waterpump as HWP, hd785_fuel_hp as HFU, hd785_fuelpump as HFP
import hd785_thermostat as HTH
import hd785_fandrive as HFD
import hd785_oilcooler as HOC
import hd785_oilfilter as HOF
import hd785_fuelblock as HFB
import hd785_eng_water as HEW
c = collection("blk")
# 22.12.2026: шаги по одному, после каждого — очистка сеток без пользователей (резцы булевых операций копились: 8,4 ГБ, сборка убита по памяти)
import gc, resource, time
_t = time.time()


def step(name, fn):
    r = fn(); n = 0
    for me in list(bpy.data.meshes):
        if me.users == 0: bpy.data.meshes.remove(me); n += 1
    gc.collect()
    rss = int(open("/proc/self/statm").read().split()[1]) * 4096 / 1e9
    print("STEP %-28s деталей %5d  убрано сеток %4d  память %.1f ГБ (пик %.1f)  %.0f с" % (name, len(c.objects), n, rss, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, time.time() - _t), flush=True)
    return r


step("HB.build_block", lambda: HB.build_block(c, M))
step("HC.build_crank", lambda: HC.build_crank(c, M))
step("HP.build_piston", lambda: HP.build_piston(c, M))
step("HCAM.build_camshaft", lambda: HCAM.build_camshaft(c, M))
step("HH.build_heads", lambda: HH.build_heads(c, M, HV.lifts()))
step("HV.build_valvetrain", lambda: HV.build_valvetrain(c, M))
step("HG.build_geartrain", lambda: HG.build_geartrain(c, M))
step("HFW.build_flywheel", lambda: HFW.build_flywheel(c, M))
step("HHS.build_housing", lambda: HHS.build_housing(c, M))
step("HPN.build_pan", lambda: HPN.build_pan(c, M))
step("HD.build_damper", lambda: HD.build_damper(c, M))
step("HOD.build_damper", lambda: HOD.build_damper(c, M))
step("HFS.build_front_support", lambda: HFS.build_front_support(c, M))
step("HI.build_intake", lambda: HI.build_intake(c, M))
step("HE.build_exhaust", lambda: HE.build_exhaust(c, M))
step("HT.build_turbos", lambda: HT.build_turbos(c, M))
step("HTO.build_turbo_oil", lambda: HTO.build_turbo_oil(c, M, HT.TURBO_OIL))
step("HOP.build_pump", lambda: HOP.build_pump(c, M))
step("HWP.build_pump", lambda: HWP.build_pump(c, M))
step("HTH.build", lambda: HTH.build(c, M))
step("HTH.build_rear", lambda: HTH.build_rear(c, M))
step("HFD.build", lambda: HFD.build(c, M))
step("HOC.build", lambda: HOC.build(c, M))
step("HOF.build", lambda: HOF.build(c, M))
step("HFU.build_rails", lambda: HFU.build_rails(c, M))
step("HFU.build_injection", lambda: HFU.build_injection(c, M))
step("HFP.build_fuel_pumps", lambda: HFP.build_fuel_pumps(c, M))
step("HFB.build", lambda: HFB.build(c, M))
step("HEW.build", lambda: HEW.build(c, M))                     # выход ОЖ из корпуса термостатов, перепуск 8A210, воздухоотвод, блок 30 (рис. 110, 153, 12)
cnt = collections.Counter(o.name.split('@')[1] for o in c.objects if '@' in o.name)
import hd785_fastener_refine as HFR; print("REFINED", HFR.refine(list(c.objects)))   # гайки, шайбы, винты, шпильки, пробки, штифты — с резьбой и фасками
print("PARTS", len(c.objects), dict(cnt))
print("MASS", {o.name.split('@')[0]: round(o["mass"], 1) for o in c.objects if o.name.startswith(("cylinder_block", "liner@", "main_cap", "crank", "main_shell", "thrust", "piston", "rod", "ring", "snap", "cam", "head", "valve", "cross"))})
for me in list(bpy.data.meshes):
    if me.users == 0: bpy.data.meshes.remove(me)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.environ.get("OUT", "."), "eng.blend")); print("SAVED")
