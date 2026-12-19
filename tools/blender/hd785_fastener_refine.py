"""Доводка крепежа сборки: упрощённые гайки, шайбы, винты, шпильки, резьбовые пробки и штифты заменяются детальными
(hd785_fastener: винтовая резьба, фаски, шестигранники) на том же месте и в том же габарите.

Деталь распознаётся по тегу имени («тег@номер@рисунок») и числу вершин; ось, радиусы и длина снимаются с прежней сетки
(ось — направление нормали граней, вдоль которого вершины лежат на наименьшем числе уровней). Масса и номер сохраняются.
Наружный торец пробки — тот, что дальше от центра двигателя (ОЦЕНКА). Вызывается в конце build_engine.py.
"""
import math
import re

import bmesh
import bpy
from mathutils import Vector

import hd785_fastener as FST

CENTRE = Vector((0.0, 0.0, 0.15))
RULES = [  # (регулярное выражение тега, вид, макс. число вершин прежней сетки)
    (re.compile(r"washer"), "washer", 200),
    (re.compile(r"(crosshead|rocker)_nut$"), "nut", 200),
    (re.compile(r"(crosshead|rocker)_screw$|turbo_stud$"), "stud", 200),
    (re.compile(r"plug_taper|plug_stocking|connector_plug"), "socket", 120),
    (re.compile(r"(damper|pan|pan_valve|gearcase|fwh_drain|fwh)_plug$"), "hexplug", 120),
    (re.compile(r"dowel|thrust_pin|snap_pin|valve_pin$"), "pin", 120),
]


def _axis(me):
    cands = {}
    for p in me.polygons:
        n = p.normal
        k = tuple(round(c, 2) for c in (n if (n.x, n.y, n.z) > (-n.x, -n.y, -n.z) else -n))
        cands[k] = cands.get(k, 0.0) + p.area
    best = None
    for k, ar in cands.items():
        d = Vector(k)
        if d.length < 0.5:
            continue
        d.normalize()
        lv = len({round(v.co.dot(d), 4) for v in me.vertices})
        key = (lv, -ar)
        if best is None or key < best[0]:
            best = (key, d)
    return best[1] if best else None


def refine(objs):
    done = {}
    for o in objs:
        if o.type != "MESH":
            continue
        tag = o.name.split("@")[0]
        kind = None
        for rx, kd, vmax in RULES:
            if rx.search(tag) and len(o.data.vertices) <= vmax:
                kind = kd
                break
        if kind is None:
            continue
        me = o.data
        a = _axis(me)
        if a is None:
            continue
        cs = [v.co for v in me.vertices]
        c = sum(cs, Vector()) / len(cs)
        s = [(q - c).dot(a) for q in cs]
        rad = [((q - c) - a * (q - c).dot(a)).length for q in cs]
        s0, s1 = min(s), max(s)
        L = s1 - s0
        ro = max(rad)
        ri = min(rad)
        if L < 2e-4 or ro < 5e-4:
            continue
        p0 = c + a * s0
        wc = o.matrix_world @ c
        if (o.matrix_world.to_3x3() @ a).dot(wc - CENTRE) < 0:          # a — наружу от центра двигателя
            a = -a
            p0 = c + a * (-s1)
        bm = bmesh.new()
        if kind == "washer":
            if ri < 0.2 * ro:
                ri = 0.52 * ro
            FST.ring_washer(bm, p0, a, ri, ro, L)
        elif kind == "nut":
            d = ro * math.cos(math.pi / 6) * 2 / 1.5
            FST.nut(bm, p0, a, d, L)
        elif kind == "stud":
            FST.stud(bm, p0, a, 2 * ro, L)
        elif kind == "socket":
            FST.stud(bm, p0, a, 2 * ro, L, socket=min(0.5 * L, 1.2 * ro))
        elif kind == "hexplug":
            FST.hex_plug(bm, p0, a, ro, L)
        elif kind == "pin":
            FST.pin(bm, p0, a, ro, L)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        new = bpy.data.meshes.new(me.name)
        bm.to_mesh(new)
        bm.free()
        for m in me.materials:
            new.materials.append(m)
        for p in new.polygons:
            p.use_smooth = True
        try:
            new.set_sharp_from_angle(angle=math.radians(35))
        except Exception:
            pass
        o.data = new
        if me.users == 0:
            bpy.data.meshes.remove(me)
        done[kind] = done.get(kind, 0) + 1
    return done
