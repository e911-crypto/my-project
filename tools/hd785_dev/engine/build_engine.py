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
c = collection("blk"); HB.build_block(c, M); HC.build_crank(c, M); HP.build_piston(c, M); HCAM.build_camshaft(c, M); HH.build_heads(c, M, HV.lifts()); HV.build_valvetrain(c, M); HG.build_geartrain(c, M); HFW.build_flywheel(c, M); HHS.build_housing(c, M); HPN.build_pan(c, M); HD.build_damper(c, M); HOD.build_damper(c, M); HFS.build_front_support(c, M); HI.build_intake(c, M); HE.build_exhaust(c, M); HT.build_turbos(c, M); HTO.build_turbo_oil(c, M, HT.TURBO_OIL); HOP.build_pump(c, M); HWP.build_pump(c, M); HTH.build(c, M); HTH.build_rear(c, M); HFD.build(c, M); HOC.build(c, M); HOF.build(c, M); HFU.build_rails(c, M); HFU.build_injection(c, M); HFP.build_fuel_pumps(c, M); HFB.build(c, M)
cnt = collections.Counter(o.name.split('@')[1] for o in c.objects if '@' in o.name)
import hd785_fastener_refine as HFR; print("REFINED", HFR.refine(list(c.objects)))   # гайки, шайбы, винты, шпильки, пробки, штифты — с резьбой и фасками
print("PARTS", len(c.objects), dict(cnt))
print("MASS", {o.name.split('@')[0]: round(o["mass"], 1) for o in c.objects if o.name.startswith(("cylinder_block", "liner@", "main_cap", "crank", "main_shell", "thrust", "piston", "rod", "ring", "snap", "cam", "head", "valve", "cross"))})
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.environ.get("OUT", "."), "eng.blend")); print("SAVED")
