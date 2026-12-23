"""Форсунки 6219-11-3100 с прижимами 6217-71-1161 (рис. A4210-001001, поз. 13…19) двигателя SAA12V140E-3.

Размеры — по фото komatsu.com: форсунка (вид 09, 0,408 мм/пкс: распылитель Ø9, пояс колец Ø23,7 при колодце Ø23,8), прижим (виды 01, 05, 09,
0,1625 мм/пкс), шайба (вид 01). Таблица: docs/measure/fuel_system_A4.md, раздел «Форсунка и прижим по фото».
Оси головки, мм: x — вдоль коленвала, h — вверх от плоскости стыка, z — наружу ряда. ОЦЕНКА: разнос клемм, место кольца 1160 среди трёх канавок.
"""
import math
import os
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_fastener as FST  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_frame as HF  # noqa: E402
import hd785_block as HB  # noqa: E402
import hd785_gearcase as GC  # noqa: E402
import hd785_geartrain as HG  # noqa: E402
import hd785_head as HH  # noqa: E402
import hd785_sdf as SD  # noqa: E402
import hd785_ext_lib as X_  # noqa: E402

FIG = "A4210-001001"
RHO = 7850.0
Y = Vector((0, 1, 0))
ARM = HH._dir_arm()                                      # боковой штуцер: от болта прижима наружу ряда
H_ARM = HH.CH_ARM * 1e3
S_THR0, S_THR = 59.0, 75.0                               # резьба M14 × 1,5 штуцера: начало и торец от оси форсунки [Ф]
R_BELT, R_GROOVE, GROOVES = 11.85, 9.8, (77.6, 84.0, 93.0)
ORING = {77.6: "6219-71-1160", 84.0: "6219-71-1150", 93.0: "6219-71-1150"}
H_TOP = HH.CL_H0 + 3.8 * HH.CL_K                         # верх прижима у болта
H_NUT = H_TOP - 1.6                                      # гнездо шайбы на прижиме; под головкой болта +5,5


LOW = [(t, HH.H_FL * 1e3 + 0.63 - HH.CL_H0) if abs(HH.CL_H0 + b - HH.H_FL * 1e3 - 0.03) < 1e-6 else (t, b) for t, b in HH.CL_LOW]      # дно камеры в отливке — на 0,6 выше цековок клапанов


def _m(*p):
    return Vector(p) / 1e3


def _rev(p, a, prof, seg=48):
    b = bmesh.new(); HG.solid_rev(b, _m(*p), a, [(r / 1e3, t / 1e3) for r, t in prof], seg); return GC._norm(b)


def _join(bm, b):
    me = bpy.data.meshes.new("t"); b.to_mesh(me); b.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)


def holder_field(Q):
    """Прижим: Q = (t от форсунки к болту, w поперёк, h), мм; вилка на буртике, стенка с болтом, хвостовик на дне камеры."""
    t, w, h = Q[:, 0], Q[:, 1], Q[:, 2]; r = np.hypot(t, w); pl = X_.rpoly(X_.ccw(HH.CL_PLAN + [(a, -b) for a, b in HH.CL_PLAN[::-1]]), 2.0, 3)
    side = X_.rpoly(X_.ccw(LOW + [q for q in HH.CL_TOP[::-1][:-1]]), 1.5, 3); d = SD.smax(SD.poly2d(Q[:, :2], pl), SD.poly2d(np.stack([t, h - HH.CL_H0], 1), side), 2.0)
    d = SD.smax(d, -np.where(t > 0, r - 10.87, np.abs(w) - 10.87), 1.2)                    # паз вилки: лыски форсунки 21,4
    return SD.smax(d, -np.maximum(r - 16.0, h - HH.CL_PAD), 1.0)                  # карман под буртик и стакан колодца


def _templates(coll, M):
    T = []

    def add(tag, pn, bm, mat="steel", rho=RHO, smooth=True):
        o = HF._obj(coll, M, tag, bm, mat, rho, smooth); o["mass"] = float(HB._vol(o) * rho); T.append((o, tag, pn)); return o
    # ---- форсунка: распылитель, гайка распылителя, пояс с тремя канавками, буртик, лыски под вилку, корпус, гайка электромагнита
    pr = [(0.6, -2.8), (2.2, -1.9), (4.5, 1.0), (4.5, 17.2), (9.0, 17.2), (9.0, 31.0), (10.6, 32.4), (10.6, 61.0), (9.0, 62.2), (9.0, 68.6), (R_BELT, 70.4)]
    for g in GROOVES: pr += [(R_BELT, g - 1.3), (R_GROOVE, g - 1.3), (R_GROOVE, g + 1.3), (R_BELT, g + 1.3)]
    pr += [(R_BELT, 97.6), (14.2, 97.6), (14.7, 98.1), (14.7, 109.3), (14.2, 109.8), (10.7, 109.8), (10.7, 130.0), (15.9, 134.0), (15.9, 143.5), (15.0, 144.5), (12.6, 144.5), (12.6, 146.0),
           (13.3, 146.0), (13.85, 146.6), (13.85, 164.6), (12.0, 165.4), (12.0, 174.0), (5.0, 174.0)]
    bm = _rev((0, 0, 0), Y, pr, 64)
    GC.bool_mf(bm, _rev((0, 0, 0), Y, [(10.0, 17.23), (10.6, 17.8), (10.6, 32.0), (8.0, 32.0)], 12), "UNION"); GC.bool_mf(bm, _rev((0, 0, 0), Y, [(11.0, 163.0), (13.85, 164.0), (13.85, 172.6), (13.0, 173.6), (11.0, 173.6)], 6), "UNION")
    GC.bool_mf(bm, _rev((0, H_ARM, 0), ARM, [(9.6, 0.0), (10.1, 0.5), (10.1, 13.0), (7.5, 19.0), (7.5, 56.3), (6.0, 57.3), (6.0, S_THR0 + 0.4)], 48), "UNION")
    FST.stud(bm, _m(0, H_ARM, 0) + ARM * (S_THR0 / 1e3), ARM, 0.014, (S_THR - S_THR0) / 1e3, conv=HF._bl); o = add("injector", "6219-11-3100", bm, "steel_light")
    o.data.materials.append(M["black"])                                                   # корпус и пояс колец чёрные, гайки распылителя и электромагнита светлые [Ф]
    for q in o.data.polygons:
        c = q.center * 1e3; q.material_index = 1 if 62.0 < c.z < 145.2 else 0
    bm = _rev((0, 0, 0), Y, [(10.0, 174.02), (10.5, 174.5), (10.5, 182.5), (9.5, 183.4), (4.6, 183.4), (4.6, 191.5), (4.0, 192.2)], 40); add("injector_connector", "(в сборе 6219-11-3100) Connector", bm, "black", 1400.0)
    for k in (1, -1):                                                                     # клеммы M4 под жгут 6261-81-9280
        bm = bmesh.new(); FST.stud(bm, _m(7.0 * k * HH.CL_N[0], 183.42, 7.0 * k * HH.CL_N[1]), Y, 0.004, 0.0160, conv=HF._bl); add("injector_terminal", "(в сборе 6219-11-3100) Terminal", bm, "zinc")
    b = bmesh.new(); HF._rev(b, _m(0, 15.7, 0), Y, [(r / 1e3, t / 1e3) for r, t in ((4.75, 0), (8.8, 0), (8.8, 1.48), (4.75, 1.48))], 40); add("injector_gasket", "6261-71-6150", b, "bronze", 8900.0, False)
    for g in GROOVES: b = bmesh.new(); HF._oring(b, _m(0, g, 0), Y, 2 * R_GROOVE / 1e3, 0.00102); add("injector_oring", ORING[g], b, "rubber", 1150.0)
    # ---- прижим, шайба, болт
    e = np.array([HH.CL_E[0], -HH.CL_E[1], 0.0]); e /= np.linalg.norm(e); E = np.array([e, [-e[1], e[0], 0.0], [0.0, 0.0, 1.0]]).T
    bm = SD.Grid((0, 0, 0), E, (-0.0135, -0.0255, 0.076), (0.0745, 0.0255, 0.130), 0.0009).mesh_fn(holder_field, 1e3); GC._norm(bm); c = (HH.CLAMP[0] * 1e3, HH.CLAMP[1] * 1e3)
    HG._drill_bm(bm, [((c[0], 140.0, c[1]), -Y, 9.0, 140.0 - H_TOP + 0.2)], 40); HG._drill_bm(bm, [((c[0], 140.0, c[1]), -Y, 6.0, 80.0)], 40)
    GC.bool_mf(bm, _rev((c[0], 0, c[1]), Y, [(5.0, H_NUT - 1.0), (6.4, H_NUT - 1.0), (8.2, H_NUT + 1.5), (8.2, H_NUT + 3.0), (5.0, H_NUT + 3.0)], 40)); add("injector_holder", "6217-71-1161", bm)
    b = bmesh.new(); HF._rev(b, _m(c[0], H_NUT, c[1]), Y, [(r / 1e3, t / 1e3) for r, t in ((5.4, 0), (6.9, 0), (8.1, 1.7), (8.1, 5.1), (7.7, 5.5), (5.4, 5.5))], 40); add("injector_holder_washer", "6217-71-1140", b, "zinc")
    b = bmesh.new(); FST.bolt(b, _m(c[0], H_NUT + 5.52, c[1]), Y, 0.010, 0.070, conv=HF._bl); add("injector_holder_bolt", "01437-01070", b, "zinc")
    return T


def build_injectors(coll, M, only=None):
    """12 комплектов; only — список (sgn, i)."""
    tmp = bpy.data.collections.new("_inj_tmp"); bpy.context.scene.collection.children.link(tmp); T = _templates(tmp, M)
    for sgn in (1, -1):
        for i in range(HB.NBANK):
            if only and (sgn, i) not in only: continue
            mm = HH.head_matrix(sgn, i)
            for t, tag, pn in T:
                o = bpy.data.objects.new(t.name, t.data); coll.objects.link(o); o.matrix_world = mm; HW._fig(FIG); HW._mark(o, tag, pn, float(t["mass"]))
    for t, *_ in T: bpy.data.objects.remove(t, do_unlink=True)
    bpy.data.collections.remove(tmp); return coll
