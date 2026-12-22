"""Число деталей по группам каталога и незамкнутые рёбра (22.12.2026, из черновика ca_count.py партии 2 охлаждения).

  FIGS=C0110-019007,C0120-009003 [PREFIX=ca_] python3 fig_count.py <scene.blend>

Имена деталей — «метка@номер@группа[.NNN]». Печатает (группа, номер, метка) → количество для сверки с каталогом (zdata.json) и
список сеток с незамкнутыми рёбрами. PREFIX — учитывать только детали с этим началом имени (например, детали двигателя ca_)."""
import collections
import os
import re
import sys

import bmesh
import bpy

bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
FIGS = set(os.environ["FIGS"].split(","))
PREFIX = tuple(p for p in os.environ.get("PREFIX", "").split(",") if p)
C = collections.Counter(); bad = []
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    n = re.sub(r"\.\d{3}$", "", o.name); p = n.split("@")
    if len(p) < 3 or p[2] not in FIGS or (PREFIX and not n.startswith(PREFIX)):
        continue
    C[(p[2], p[1], p[0])] += 1
    bm = bmesh.new(); bm.from_mesh(o.data)
    ne = sum(1 for e in bm.edges if not e.is_manifold); bm.free()
    if ne:
        bad.append((o.name, ne))
for k in sorted(C):
    print(k, C[k])
print("деталей", sum(C.values()), "; незамкнутые рёбра:", len(bad), bad[:12])
